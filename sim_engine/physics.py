"""
物理模型模块 - 模拟真实物理行为
"""
import math
import time
import random
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class PIDController:
    """PID 控制器，模拟真实 PID 行为"""
    kp: float = 1.0
    ki: float = 0.0
    kd: float = 0.0
    output_min: float = 0.0
    output_max: float = 100.0
    _integral: float = 0.0
    _prev_error: float = 0.0
    _prev_time: float = 0.0

    def compute(self, setpoint: float, process_value: float, dt: float) -> float:
        """计算 PID 输出"""
        if dt <= 0:
            return 0.0
        
        error = setpoint - process_value
        
        # 比例
        p_term = self.kp * error
        
        # 积分（带抗饱和）
        self._integral += error * dt
        # 抗积分饱和
        max_integral = (self.output_max - abs(p_term)) / max(self.ki, 0.001)
        self._integral = max(-max_integral, min(max_integral, self._integral))
        i_term = self.ki * self._integral
        
        # 微分
        d_term = self.kd * (error - self._prev_error) / dt
        self._prev_error = error
        
        # 总输出
        output = p_term + i_term + d_term
        return max(self.output_min, min(self.output_max, output))

    def reset(self):
        """重置 PID 状态"""
        self._integral = 0.0
        self._prev_error = 0.0


@dataclass
class FirstOrderLag:
    """一阶惯性环节 - 模拟温度、液位等缓慢变化量"""
    time_constant: float  # 时间常数（秒）
    gain: float = 1.0     # 增益
    _value: float = 0.0
    _target: float = 0.0

    def update(self, target: float, dt: float) -> float:
        """更新输出值"""
        self._target = target
        if self.time_constant <= 0:
            self._value = target * self.gain
            return self._value
        
        alpha = dt / (self.time_constant + dt)
        self._value += alpha * (target * self.gain - self._value)
        return self._value

    @property
    def value(self) -> float:
        return self._value


@dataclass
class TransportDelay:
    """纯滞后环节 - 模拟输送延迟"""
    delay_time: float  # 延迟时间（秒）
    _buffer: list = field(default_factory=list)
    _sample_time: float = 0.1

    def update(self, value: float, dt: float) -> float:
        """更新延迟输出"""
        samples_needed = int(self.delay_time / self._sample_time)
        self._buffer.append(value)
        
        if len(self._buffer) > samples_needed:
            return self._buffer.pop(0)
        return 0.0


@dataclass
class NoiseGenerator:
    """噪声发生器 - 模拟传感器噪声"""
    amplitude: float = 0.0
    noise_type: str = "uniform"  # "uniform", "gaussian", "random_walk"
    _walk_value: float = 0.0

    def generate(self) -> float:
        """生成噪声"""
        if self.amplitude <= 0:
            return 0.0
        
        if self.noise_type == "gaussian":
            return random.gauss(0, self.amplitude / 3)
        elif self.noise_type == "random_walk":
            self._walk_value += random.uniform(-self.amplitude, self.amplitude) * 0.1
            self._walk_value = max(-self.amplitude * 5, min(self.amplitude * 5, self._walk_value))
            return self._walk_value
        else:  # uniform
            return random.uniform(-self.amplitude, self.amplitude)


class TankModel:
    """储罐/料仓模型"""
    
    def __init__(self, capacity: float, initial_level: float = 0.0):
        self.capacity = capacity  # 容量（kg 或 L）
        self.level = initial_level  # 当前料位
        self.inflow_rate = 0.0  # 进料速率
        self.outflow_rate = 0.0  # 出料速率
        self._noise = NoiseGenerator(amplitude=0.1, noise_type="gaussian")
        
    def update(self, dt: float) -> float:
        """更新料位"""
        net_flow = self.inflow_rate - self.outflow_rate
        self.level += net_flow * dt / 60.0  # 速率单位：kg/min 或 L/min
        self.level = max(0, min(self.capacity, self.level))
        # 添加噪声后再次限制范围，防止噪声导致越界
        noisy_level = self.level + self._noise.generate()
        return max(0, min(self.capacity, noisy_level))
    
    @property
    def level_pct(self) -> float:
        """料位百分比"""
        if self.capacity <= 0:
            return 0.0
        return (self.level / self.capacity) * 100.0
    
    @property
    def level_high(self) -> bool:
        """高料位报警"""
        return self.level_pct >= 90.0
    
    @property
    def level_low(self) -> bool:
        """低料位报警"""
        return self.level_pct <= 10.0


class ReactorModel:
    """反应釜模型 - 包含温度、压力、液位、搅拌"""
    
    def __init__(self, volume_l: float, max_temp: float = 150.0, max_pressure: float = 5.0):
        self.volume_l = volume_l
        self.max_temp = max_temp
        self.max_pressure = max_pressure
        
        # 状态变量
        self.temp_c = 25.0  # 当前温度
        self.pressure_bar = 1.0  # 当前压力
        self.level_pct = 0.0  # 液位百分比
        self.agitator_rpm = 0.0  # 搅拌转速
        
        # 控制输入
        self.heater_on = False
        self.cooler_on = False
        self.agitator_cmd = False
        self.temp_sp = 25.0
        self.pressure_sp = 1.0
        self.agitator_sp_rpm = 0.0
        
        # 物理参数
        self.heater_power_kw = 20.0
        self.cooler_power_kw = 15.0
        self.ambient_temp = 25.0
        self.heat_capacity = 4.18  # kJ/(kg·K)，假设水基
        self.density = 1.0  # kg/L
        
        # 动态模型
        self._temp_lag = FirstOrderLag(time_constant=60.0)  # 60秒热惯性
        self._pressure_lag = FirstOrderLag(time_constant=30.0)
        self._agitation_lag = FirstOrderLag(time_constant=5.0)
        
        # 噪声
        self._temp_noise = NoiseGenerator(amplitude=0.3, noise_type="gaussian")
        self._pressure_noise = NoiseGenerator(amplitude=0.02, noise_type="gaussian")
        
    def update(self, dt: float) -> None:
        """更新反应釜状态"""
        # 搅拌转速跟踪
        target_rpm = self.agitator_sp_rpm if self.agitator_cmd else 0.0
        self.agitator_rpm = self._agitation_lag.update(target_rpm, dt)
        
        # 温度计算
        mass_kg = self.level_pct / 100.0 * self.volume_l * self.density
        if mass_kg > 0.1:  # 至少有 0.1kg 物料才计算温度
            # 加热/冷却功率
            heat_input = 0.0
            if self.heater_on:
                heat_input += self.heater_power_kw
            if self.cooler_on:
                heat_input -= self.cooler_power_kw
            
            # 自然散热
            heat_loss = 0.5 * (self.temp_c - self.ambient_temp) / 60.0  # kW
            
            # 温度变化
            temp_change = (heat_input - heat_loss) * dt / (mass_kg * self.heat_capacity)
            self.temp_c += temp_change
        
        # 温度限制（无论是否有物料都要限制）
        self.temp_c = max(0, min(self.max_temp, self.temp_c))
        
        # 压力计算（简化：温度升高导致压力升高）
        if self.level_pct > 5:
            # 理想气体近似
            temp_factor = (self.temp_c + 273.15) / (25.0 + 273.15)
            self.pressure_bar = 1.0 * temp_factor + (self.level_pct / 100.0) * 0.5
            self.pressure_bar = max(0, min(self.max_pressure, self.pressure_bar))
        else:
            self.pressure_bar = 1.0  # 无物料时保持常压
        
        # 添加噪声（幅度很小，不会导致溢出）
        self.temp_c += self._temp_noise.generate()
        self.pressure_bar += self._pressure_noise.generate()
        
        # 最终限制，防止噪声累积导致溢出
        self.temp_c = max(0, min(self.max_temp, self.temp_c))
        self.pressure_bar = max(0, min(self.max_pressure, self.pressure_bar))
    
    @property
    def agitator_running(self) -> bool:
        return self.agitator_rpm > 10
    
    @property
    def temp_high_alarm(self) -> bool:
        return self.temp_c >= self.max_temp * 0.9
    
    @property
    def pressure_high_alarm(self) -> bool:
        return self.pressure_bar >= self.max_pressure * 0.9


class ConveyorModel:
    """输送机模型"""
    
    def __init__(self, length_m: float, speed_max_ms: float):
        self.length_m = length_m
        self.speed_max_ms = speed_max_ms
        
        # 状态
        self.running = False
        self.speed_pct = 0.0  # 速度百分比
        self.direction = 1  # 1=正向, -1=反向
        
        # 动态
        self._speed_lag = FirstOrderLag(time_constant=2.0)  # 加速/减速
        self._current_speed_ms = 0.0
        self._position_m = 0.0
        self._encoder_pulses = 0
        
    def update(self, dt: float) -> None:
        """更新输送机状态"""
        # 速度跟踪
        target_speed = (self.speed_pct / 100.0) * self.speed_max_ms if self.running else 0.0
        self._current_speed_ms = self._speed_lag.update(target_speed, dt)
        
        # 位置更新
        self._position_m += self._current_speed_ms * dt * self.direction
        
        # 编码器脉冲（假设 1000 脉冲/米）
        self._encoder_pulses += int(abs(self._current_speed_ms) * dt * 1000)
    
    @property
    def current_speed_ms(self) -> float:
        return self._current_speed_ms
    
    @property
    def encoder_pulses(self) -> int:
        return self._encoder_pulses
    
    def reset_position(self):
        self._position_m = 0.0
        self._encoder_pulses = 0


class ScaleModel:
    """称重模型 - 模拟高精度称重行为"""
    
    def __init__(self, capacity_kg: float, resolution_g: float = 1.0, response_time_ms: float = 100):
        self.capacity_kg = capacity_kg
        self.resolution_g = resolution_g
        self.response_time_ms = response_time_ms
        
        # 状态
        self.weight_kg = 0.0
        self.target_weight_kg = 0.0
        self.stable = True
        
        # 动态
        self._display_weight = 0.0
        self._response_lag = FirstOrderLag(time_constant=response_time_ms / 1000.0)
        self._noise = NoiseGenerator(amplitude=resolution_g / 1000 * 2, noise_type="gaussian")
        self._stable_counter = 0
        
    def update(self, dt: float, inflow_kg_s: float = 0.0) -> float:
        """更新称重值"""
        # 实际重量变化
        self.weight_kg += inflow_kg_s * dt
        self.weight_kg = max(0, min(self.capacity_kg, self.weight_kg))
        
        # 显示值（带延迟和噪声）
        self._display_weight = self._response_lag.update(self.weight_kg, dt)
        display_with_noise = self._display_weight + self._noise.generate()
        
        # 量化到分辨率
        display_quantized = round(display_with_noise * 1000 / self.resolution_g) * self.resolution_g / 1000
        
        # 稳定判断
        diff = abs(display_quantized - self.weight_kg)
        if diff < self.resolution_g / 1000 * 3:
            self._stable_counter += 1
        else:
            self._stable_counter = 0
        self.stable = self._stable_counter > 10 and inflow_kg_s < 0.01
        
        return display_quantized
    
    def tare(self):
        """去皮"""
        self.weight_kg = 0.0
        self._display_weight = 0.0


class GateValveModel:
    """阀门模型 - 支持双速进料"""
    
    def __init__(self, fast_rate_kg_s: float, slow_rate_kg_s: float):
        self.fast_rate_kg_s = fast_rate_kg_s
        self.slow_rate_kg_s = slow_rate_kg_s
        
        # 状态
        self.open_cmd = False
        self.close_cmd = False
        self.open_fb = False
        self.closed_fb = True
        
        # 动态
        self._opening = False
        self._closing = False
        self._position_pct = 0.0  # 0=全关, 100=全开
        self._open_time = 0.5  # 开阀时间（秒）
        self._close_time = 0.5
        
    def update(self, dt: float) -> float:
        """更新阀门状态，返回当前流量 kg/s"""
        # 开阀
        if self.open_cmd and not self.close_cmd:
            if self._position_pct < 100:
                self._position_pct += dt / self._open_time * 100
                self._opening = True
            self._position_pct = min(100, self._position_pct)
            self.open_fb = self._position_pct >= 95
            self.closed_fb = self._position_pct <= 5
        
        # 关阀
        elif self.close_cmd or not self.open_cmd:
            if self._position_pct > 0:
                self._position_pct -= dt / self._close_time * 100
                self._closing = True
            self._position_pct = max(0, self._position_pct)
            self.open_fb = self._position_pct >= 95
            self.closed_fb = self._position_pct <= 5
        
        # 计算流量
        if self._position_pct > 95:
            return self.fast_rate_kg_s
        elif self._position_pct > 50:
            return self.slow_rate_kg_s
        elif self._position_pct > 5:
            return self.slow_rate_kg_s * 0.5
        return 0.0
    
    @property
    def current_rate_kg_s(self) -> float:
        """当前流量"""
        if self._position_pct > 95:
            return self.fast_rate_kg_s
        elif self._position_pct > 50:
            return self.slow_rate_kg_s
        elif self._position_pct > 5:
            return self.slow_rate_kg_s * 0.5
        return 0.0


class PumpModel:
    """泵模型"""
    
    def __init__(self, flow_max_l_min: float, head_m: float):
        self.flow_max_l_min = flow_max_l_min
        self.head_m = head_m
        
        # 状态
        self.running = False
        self.speed_pct = 100.0
        
        # 动态
        self._flow_lag = FirstOrderLag(time_constant=1.0)
        self._current_flow = 0.0
        
    def update(self, dt: float) -> float:
        """更新泵状态，返回当前流量 L/min"""
        target_flow = (self.speed_pct / 100.0) * self.flow_max_l_min if self.running else 0.0
        self._current_flow = self._flow_lag.update(target_flow, dt)
        return self._current_flow
    
    @property
    def current_flow_l_min(self) -> float:
        return self._current_flow


class RobotModel:
    """机器人模型 - 模拟码垛机器人"""
    
    def __init__(self, cycle_time_s: float, payload_kg: float):
        self.cycle_time_s = cycle_time_s
        self.payload_kg = payload_kg
        
        # 状态
        self.ready = True
        self.busy = False
        self.fault = False
        
        # 动态
        self._cycle_start_time = 0.0
        self._cycle_progress = 0.0
        
    def start_cycle(self) -> bool:
        """启动一个工作周期"""
        if not self.ready or self.busy or self.fault:
            return False
        self.ready = False
        self.busy = True
        self._cycle_start_time = time.time()
        self._cycle_progress = 0.0
        return True
    
    def update(self, dt: float) -> bool:
        """更新机器人状态，返回是否完成周期"""
        if not self.busy:
            return False
        
        elapsed = time.time() - self._cycle_start_time
        self._cycle_progress = elapsed / self.cycle_time_s
        
        if self._cycle_progress >= 1.0:
            self.busy = False
            self.ready = True
            self._cycle_progress = 0.0
            return True
        return False
    
    @property
    def cycle_progress(self) -> float:
        return min(1.0, self._cycle_progress)
    
    def set_fault(self, fault: bool):
        self.fault = fault
        if fault:
            self.busy = False
            self.ready = False
