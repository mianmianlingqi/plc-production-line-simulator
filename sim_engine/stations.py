"""
工站模型模块 - 定义产线各工站的完整行为
"""
import time
import random
from typing import Dict, List, Optional, Any
from .physics import (
    TankModel, ReactorModel, ConveyorModel, ScaleModel,
    GateValveModel, PumpModel, RobotModel, FirstOrderLag, NoiseGenerator
)


class RawMaterialStorage:
    """原料仓储工站"""
    
    def __init__(self, config: dict):
        self.silos: Dict[str, TankModel] = {}
        self.conveyors: Dict[str, ConveyorModel] = {}
        
        # 初始化料仓
        for silo_cfg in config.get("silos", []):
            silo_id = silo_cfg["id"]
            self.silos[silo_id] = TankModel(
                capacity=silo_cfg["capacity_kg"],
                initial_level=silo_cfg.get("initial_kg", 0)
            )
        
        # 初始化输送机
        for conv_cfg in config.get("conveyors", []):
            conv_id = conv_cfg["id"]
            self.conveyors[conv_id] = ConveyorModel(
                length_m=conv_cfg["length_m"],
                speed_max_ms=conv_cfg["speed_max_ms"]
            )
    
    def update(self, dt: float, commands: dict) -> dict:
        """更新工站状态 - commands 使用实际值"""
        states = {}
        
        # 更新料仓
        for silo_id, silo in self.silos.items():
            # 检查是否有出料（输送到秤）
            conv_id = f"C{silo_id[1:]}"  # S01 -> C01
            if conv_id in self.conveyors:
                conv = self.conveyors[conv_id]
                if conv.running:
                    # 出料速率与输送速度成正比
                    silo.outflow_rate = conv.current_speed_ms * 5  # 简化模型
            else:
                silo.outflow_rate = 0
            
            level = silo.update(dt)
            states[f"silo_{silo_id}.level_pct"] = level / silo.capacity * 100
            states[f"silo_{silo_id}.level_high"] = silo.level_high
            states[f"silo_{silo_id}.level_low"] = silo.level_low
        
        # 更新输送机
        for conv_id, conv in self.conveyors.items():
            start_cmd = commands.get(f"conveyor_{conv_id}.start_cmd", False)
            speed_pct = commands.get(f"conveyor_{conv_id}.speed_pct", 0.0)  # 实际值: 0-100%
            
            conv.running = start_cmd
            conv.speed_pct = speed_pct
            conv.update(dt)
            
            states[f"conveyor_{conv_id}.running"] = conv.running
            states[f"conveyor_{conv_id}.speed_pct"] = conv.speed_pct  # 输出实际值
        
        return states


class WeighingBatching:
    """称重配料工站"""
    
    def __init__(self, config: dict):
        self.scales: Dict[str, ScaleModel] = {}
        self.gates: Dict[str, GateValveModel] = {}
        
        # 初始化秤
        for scale_cfg in config.get("scales", []):
            scale_id = scale_cfg["id"]
            self.scales[scale_id] = ScaleModel(
                capacity_kg=scale_cfg["capacity_kg"],
                resolution_g=scale_cfg.get("resolution_g", 1),
                response_time_ms=scale_cfg.get("response_time_ms", 100)
            )
        
        # 初始化阀门
        for gate_cfg in config.get("gates", []):
            gate_id = gate_cfg["id"]
            self.gates[gate_id] = GateValveModel(
                fast_rate_kg_s=gate_cfg.get("fast_kg_s", 2.0),
                slow_rate_kg_s=gate_cfg.get("slow_kg_s", 0.3)
            )
    
    def update(self, dt: float, commands: dict) -> dict:
        """更新工站状态"""
        states = {}
        
        # 更新阀门和秤
        for i in range(1, 7):
            gate_id = f"G{i:02d}"
            scale_id = f"W{i:02d}"
            
            if gate_id in self.gates and scale_id in self.scales:
                gate = self.gates[gate_id]
                scale = self.scales[scale_id]
                
                # 阀门控制
                gate.open_cmd = commands.get(f"gate_{gate_id}.open_cmd", False)
                gate.close_cmd = commands.get(f"gate_{gate_id}.close_cmd", False)
                flow_rate = gate.update(dt)
                
                # 秤更新（接收阀门来料）
                weight = scale.update(dt, inflow_kg_s=flow_rate)
                
                states[f"gate_{gate_id}.open_fb"] = gate.open_fb
                states[f"gate_{gate_id}.closed_fb"] = gate.closed_fb
                states[f"scale_{scale_id}.weight_kg"] = weight  # 直接返回实际重量(kg)
                states[f"scale_{scale_id}.stable"] = scale.stable
        
        return states


class MixingReaction:
    """混合反应工站"""
    
    def __init__(self, config: dict):
        self.reactors: Dict[str, ReactorModel] = {}
        
        for reactor_cfg in config.get("reactors", []):
            reactor_id = reactor_cfg["id"]
            reactor = ReactorModel(
                volume_l=reactor_cfg["volume_l"],
                max_temp=reactor_cfg.get("max_temp_c", 150),
                max_pressure=reactor_cfg.get("max_pressure_bar", 5)
            )
            reactor.heater_power_kw = reactor_cfg.get("heater_power_kw", 20)
            reactor.cooler_power_kw = reactor_cfg.get("cooler_power_kw", 15)
            self.reactors[reactor_id] = reactor
    
    def update(self, dt: float, commands: dict) -> dict:
        """更新工站状态 - commands 使用实际值"""
        states = {}
        
        for reactor_id, reactor in self.reactors.items():
            # 控制输入（实际值）
            reactor.heater_on = commands.get(f"reactor_{reactor_id}.heater_cmd", False)
            reactor.cooler_on = commands.get(f"reactor_{reactor_id}.cooler_cmd", False)
            reactor.agitator_cmd = commands.get(f"reactor_{reactor_id}.agitator_cmd", False)
            
            # 设定值（实际值，由通信层从PLC原始值转换而来）
            reactor.temp_sp = commands.get(f"reactor_{reactor_id}.temp_sp", 25.0)  # °C
            reactor.pressure_sp = commands.get(f"reactor_{reactor_id}.pressure_sp", 1.0)  # bar
            reactor.agitator_sp_rpm = commands.get(f"reactor_{reactor_id}.agitator_sp_rpm", 0.0)  # rpm
            
            # 更新物理模型
            reactor.update(dt)
            
            # 输出状态（实际值）
            states[f"reactor_{reactor_id}.temp_c"] = reactor.temp_c
            states[f"reactor_{reactor_id}.pressure_bar"] = reactor.pressure_bar
            states[f"reactor_{reactor_id}.level_pct"] = reactor.level_pct
            states[f"reactor_{reactor_id}.temp_high_alarm"] = reactor.temp_high_alarm
            states[f"reactor_{reactor_id}.pressure_high_alarm"] = reactor.pressure_high_alarm
            states[f"reactor_{reactor_id}.agitator_running"] = reactor.agitator_running
        
        return states


class ProductStorage:
    """成品暂存工站"""
    
    def __init__(self, config: dict):
        self.tanks: Dict[str, TankModel] = {}
        self.pumps: Dict[str, PumpModel] = {}
        
        for tank_cfg in config.get("tanks", []):
            tank_id = tank_cfg["id"]
            self.tanks[tank_id] = TankModel(
                capacity=tank_cfg["capacity_l"]
            )
        
        for pump_cfg in config.get("pumps", []):
            pump_id = pump_cfg["id"]
            self.pumps[pump_id] = PumpModel(
                flow_max_l_min=pump_cfg.get("flow_max_l_min", 100),
                head_m=pump_cfg.get("head_m", 20)
            )
    
    def update(self, dt: float, commands: dict) -> dict:
        """更新工站状态 - commands 使用实际值"""
        states = {}
        
        # 更新成品罐
        for tank_id, tank in self.tanks.items():
            level = tank.update(dt)
            states[f"tank_{tank_id}.level_pct"] = level / tank.capacity * 100  # 实际值: 0-100%
            states[f"tank_{tank_id}.level_high"] = tank.level_high
            states[f"tank_{tank_id}.level_low"] = tank.level_low
        
        # 更新泵
        for pump_id, pump in self.pumps.items():
            pump.running = commands.get(f"pump_{pump_id}.start_cmd", False)
            speed_pct = commands.get(f"pump_{pump_id}.speed_pct", 100.0)  # 实际值: 0-100%
            pump.speed_pct = speed_pct
            pump.update(dt)
            states[f"pump_{pump_id}.running"] = pump.running
            states[f"pump_{pump_id}.speed_pct"] = pump.speed_pct  # 输出实际值
        
        return states


class FillingLine:
    """灌装线工站"""
    
    def __init__(self, config: dict):
        self.conveyor = ConveyorModel(
            length_m=config["conveyor"]["length_m"],
            speed_max_ms=config["conveyor"]["speed_max_ms"]
        )
        self.filling_heads = config.get("filling_heads", 8)
        
        # 灌装状态
        self.bottle_present = False
        self.head_open = False
        self.current_weight_g = 0.0
        self.target_weight_g = 500.0
        self.bottle_count = 0
        
        # 动态
        self._filling = False
        self._fill_start_time = 0.0
        self._flow_rate_g_s = 500.0  # 默认灌装速率
        self._noise = NoiseGenerator(amplitude=1.0, noise_type="gaussian")
    
    def update(self, dt: float, commands: dict) -> dict:
        """更新工站状态 - commands 使用实际值"""
        states = {}
        
        # 输送控制
        self.conveyor.running = commands.get("filling_conveyor.start_cmd", False)
        speed_pct = commands.get("filling_conveyor.speed_pct", 0.0)  # 实际值: 0-100%
        self.conveyor.speed_pct = speed_pct
        self.conveyor.update(dt)
        
        # 目标重量（实际值，单位：g）
        self.target_weight_g = commands.get("filling_station.target_weight_g", 500.0)
        
        # 灌装头控制
        self.head_open = commands.get("filling_station.head_open_cmd", False)
        
        # 模拟瓶子到达（简化：周期性地模拟有瓶）
        if self.conveyor.running:
            # 每 3 秒模拟一个瓶子到达
            if not hasattr(self, '_bottle_timer'):
                self._bottle_timer = 0.0
            self._bottle_timer += dt
            if self._bottle_timer >= 3.0:
                self.bottle_present = True
                self._bottle_timer = 0.0
                self.current_weight_g = 0.0
            elif self._bottle_timer >= 2.5:
                self.bottle_present = False
        else:
            self.bottle_present = False
        
        # 灌装过程
        if self.head_open and self.bottle_present:
            if not self._filling:
                self._filling = True
                self._fill_start_time = time.time()
            
            elapsed = time.time() - self._fill_start_time
            self.current_weight_g += self._flow_rate_g_s * dt
            self.current_weight_g += self._noise.generate()
            
            # 灌装完成
            if self.current_weight_g >= self.target_weight_g:
                self.bottle_count += 1
                self._filling = False
                self.bottle_present = False
        else:
            self._filling = False
            if not self.bottle_present:
                self.current_weight_g = 0.0
        
        # 输出状态（实际值）
        states["filling_conveyor.running"] = self.conveyor.running
        states["filling_conveyor.speed_pct"] = self.conveyor.speed_pct  # 实际值: 0-100%
        states["filling_conveyor.encoder_pulse"] = self.conveyor.encoder_pulses
        states["filling_station.bottle_present"] = self.bottle_present
        states["filling_station.current_weight_g"] = self.current_weight_g  # 实际值: g
        states["filling_station.target_weight_g"] = self.target_weight_g  # 实际值: g
        states["filling_station.bottle_count"] = self.bottle_count
        
        return states


class LabelingInspection:
    """贴标检测工站"""
    
    def __init__(self, config: dict):
        self.bottle_present = False
        self.label_applied = False
        self.inspection_pass = True
        self.reject_cmd = False
        
        # 动态
        self._label_timer = 0.0
        self._reject_rate = config.get("camera", {}).get("reject_rate_pct", 2) / 100
    
    def update(self, dt: float, commands: dict) -> dict:
        """更新工站状态"""
        states = {}
        
        start_cmd = commands.get("labeling_station.start_cmd", False)
        self.reject_cmd = commands.get("inspection_station.reject_cmd", False)
        
        if start_cmd:
            # 模拟瓶子到达贴标位
            self._label_timer += dt
            if self._label_timer >= 2.0:
                self.bottle_present = True
                self._label_timer = 0.0
            
            if self.bottle_present:
                # 贴标
                self.label_applied = True
                # 检测（有概率不合格）
                self.inspection_pass = random.random() > self._reject_rate
                
                # 5秒后瓶子离开
                if self._label_timer >= 1.0:
                    self.bottle_present = False
                    self.label_applied = False
        else:
            self.bottle_present = False
            self.label_applied = False
        
        states["labeling_station.bottle_present"] = self.bottle_present
        states["labeling_station.label_applied"] = self.label_applied
        states["inspection_station.pass"] = self.inspection_pass
        
        return states


class PalletizingStation:
    """码垛入库工站"""
    
    def __init__(self, config: dict):
        self.robot = RobotModel(
            cycle_time_s=config["robot"]["cycle_time_s"],
            payload_kg=config["robot"]["payload_kg"]
        )
        self.conveyor = ConveyorModel(
            length_m=config["conveyor_in"]["length_m"],
            speed_max_ms=config["conveyor_in"]["speed_max_ms"]
        )
        
        self.boxes_per_layer = config.get("boxes_per_layer", 12)
        self.layers_per_pallet = config.get("layers_per_pallet", 5)
        
        self.box_present = False
        self.box_count = 0
        self.pallet_full = False
        
        self._current_layer_boxes = 0
        self._current_layers = 0
    
    def update(self, dt: float, commands: dict) -> dict:
        """更新工站状态"""
        states = {}
        
        # 输送控制
        self.conveyor.running = commands.get("palletizing_station.conveyor_start_cmd", False)
        self.conveyor.update(dt)
        
        # 机器人控制
        start_cycle = commands.get("robot.start_cycle_cmd", False)
        if start_cycle and self.box_present and self.robot.ready:
            self.robot.start_cycle()
            self.box_present = False
            self.box_count += 1
            self._current_layer_boxes += 1
            
            # 层满换层
            if self._current_layer_boxes >= self.boxes_per_layer:
                self._current_layer_boxes = 0
                self._current_layers += 1
            
            # 托盘满
            if self._current_layers >= self.layers_per_pallet:
                self.pallet_full = True
        
        self.robot.update(dt)
        
        # 模拟箱子到达
        if self.conveyor.running and not self.box_present:
            if not hasattr(self, '_box_timer'):
                self._box_timer = 0.0
            self._box_timer += dt
            if self._box_timer >= 5.0:
                self.box_present = True
                self._box_timer = 0.0
        
        states["palletizing_station.box_present"] = self.box_present
        states["palletizing_station.box_count"] = self.box_count
        states["palletizing_station.pallet_full"] = self.pallet_full
        states["robot.ready"] = self.robot.ready
        states["robot.busy"] = self.robot.busy
        states["robot.fault"] = self.robot.fault
        
        return states


class SafetySystem:
    """安全系统"""
    
    def __init__(self):
        self.estop_zones = {1: False, 2: False, 3: False}
        self.safety_doors = {1: True, 2: True, 3: True}  # True=关闭
    
    def update(self, dt: float, commands: dict) -> dict:
        """更新安全状态"""
        states = {}
        
        for zone_id in self.estop_zones:
            states[f"safety.estop_zone{zone_id}"] = self.estop_zones[zone_id]
        
        for door_id in self.safety_doors:
            states[f"safety.door{door_id}_closed"] = self.safety_doors[door_id]
        
        return states
    
    def trigger_estop(self, zone: int):
        """触发急停"""
        if zone in self.estop_zones:
            self.estop_zones[zone] = True
    
    def reset_estop(self, zone: int):
        """复位急停"""
        if zone in self.estop_zones:
            self.estop_zones[zone] = False
    
    def open_door(self, door: int):
        """打开安全门"""
        if door in self.safety_doors:
            self.safety_doors[door] = False
    
    def close_door(self, door: int):
        """关闭安全门"""
        if door in self.safety_doors:
            self.safety_doors[door] = True
