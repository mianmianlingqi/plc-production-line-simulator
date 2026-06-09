"""
故障注入模块 - 模拟各种设备故障和异常工况
"""
import random
import time
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum


class FaultType(Enum):
    """故障类型"""
    STUCK = "stuck"              # 卡死（阀门、电机）
    DRIFT = "drift"              # 漂移（传感器）
    NOISE = "noise"              # 噪声增大
    OFFSET = "offset"            # 偏移
    SHORT = "short"              # 短路（信号固定）
    OPEN = "open"                # 断路（信号归零）
    INTERMITTENT = "intermittent" # 间歇性故障
    DELAY = "delay"              # 响应延迟
    LEAK = "leak"                # 泄漏
    BLOCKAGE = "blockage"        # 堵塞


@dataclass
class Fault:
    """故障定义"""
    id: str
    name: str
    fault_type: FaultType
    target_var: str           # 目标变量
    severity: float = 1.0     # 严重程度 0-1
    start_time: float = 0.0   # 开始时间
    duration: float = -1.0    # 持续时间，-1=永久
    params: dict = field(default_factory=dict)
    active: bool = True
    
    def is_expired(self, current_time: float) -> bool:
        """检查是否过期"""
        if self.duration < 0:
            return False
        return current_time > self.start_time + self.duration


class FaultManager:
    """故障管理器"""
    
    def __init__(self):
        self.faults: Dict[str, Fault] = {}
        self.fault_history: List[dict] = []
        self._random_fault_enabled = False
        self._random_fault_probability = 0.001  # 每周期故障概率
        self._callbacks: Dict[str, List[Callable]] = {}
    
    def add_fault(self, fault: Fault) -> str:
        """添加故障"""
        fault.start_time = time.time()
        self.faults[fault.id] = fault
        self.fault_history.append({
            "time": fault.start_time,
            "action": "add",
            "fault_id": fault.id,
            "fault_type": fault.fault_type.value,
            "target": fault.target_var,
            "severity": fault.severity
        })
        self._notify("fault_added", fault)
        return fault.id
    
    def remove_fault(self, fault_id: str) -> bool:
        """移除故障"""
        if fault_id in self.faults:
            fault = self.faults.pop(fault_id)
            fault.active = False
            self.fault_history.append({
                "time": time.time(),
                "action": "remove",
                "fault_id": fault_id
            })
            self._notify("fault_removed", fault)
            return True
        return False
    
    def clear_all_faults(self):
        """清除所有故障"""
        for fault_id in list(self.faults.keys()):
            self.remove_fault(fault_id)
    
    def get_active_faults(self) -> List[Fault]:
        """获取活动故障列表"""
        current_time = time.time()
        active = []
        expired = []
        
        for fault_id, fault in self.faults.items():
            if fault.is_expired(current_time):
                expired.append(fault_id)
            elif fault.active:
                active.append(fault)
        
        # 清理过期故障
        for fault_id in expired:
            self.remove_fault(fault_id)
        
        return active
    
    def apply_faults(self, states: dict) -> dict:
        """将故障应用到仿真状态"""
        modified_states = states.copy()
        current_time = time.time()
        
        for fault in self.get_active_faults():
            target = fault.target_var
            if target not in modified_states:
                continue
            
            value = modified_states[target]
            modified_states[target] = self._apply_fault(value, fault, current_time)
        
        return modified_states
    
    def _apply_fault(self, value, fault: Fault, current_time: float):
        """应用单个故障"""
        severity = fault.severity
        
        if fault.fault_type == FaultType.STUCK:
            # 卡死：值不再变化
            return fault.params.get("stuck_value", value)
        
        elif fault.fault_type == FaultType.DRIFT:
            # 漂移：值缓慢偏移
            drift_rate = fault.params.get("drift_rate", 0.1) * severity
            elapsed = current_time - fault.start_time
            return value + drift_rate * elapsed
        
        elif fault.fault_type == FaultType.NOISE:
            # 噪声增大
            noise_level = fault.params.get("noise_level", 10.0) * severity
            return value + random.uniform(-noise_level, noise_level)
        
        elif fault.fault_type == FaultType.OFFSET:
            # 固定偏移
            offset = fault.params.get("offset", 10.0) * severity
            return value + offset
        
        elif fault.fault_type == FaultType.SHORT:
            # 短路：信号固定在某个值
            return fault.params.get("short_value", 27648)
        
        elif fault.fault_type == FaultType.OPEN:
            # 断路：信号归零
            return 0
        
        elif fault.fault_type == FaultType.INTERMITTENT:
            # 间歇性故障
            interval = fault.params.get("interval", 5.0)
            duty = fault.params.get("duty", 0.3)
            elapsed = current_time - fault.start_time
            phase = (elapsed % interval) / interval
            if phase < duty:
                return fault.params.get("fault_value", 0)
            return value
        
        elif fault.fault_type == FaultType.DELAY:
            # 延迟：这里简化为返回旧值
            # 实际实现需要缓存历史值
            delay_time = fault.params.get("delay_time", 2.0)
            return value  # 简化处理
        
        elif fault.fault_type == FaultType.LEAK:
            # 泄漏：值缓慢下降
            leak_rate = fault.params.get("leak_rate", 0.5) * severity
            elapsed = current_time - fault.start_time
            return max(0, value - leak_rate * elapsed)
        
        elif fault.fault_type == FaultType.BLOCKAGE:
            # 堵塞：流量降低
            blockage_pct = fault.params.get("blockage_pct", 50) * severity / 100
            return value * (1 - blockage_pct)
        
        return value
    
    def enable_random_faults(self, probability: float = 0.001):
        """启用随机故障"""
        self._random_fault_enabled = True
        self._random_fault_probability = probability
    
    def disable_random_faults(self):
        """禁用随机故障"""
        self._random_fault_enabled = False
    
    def check_random_faults(self, available_targets: List[str]):
        """检查并随机注入故障"""
        if not self._random_fault_enabled:
            return
        
        if random.random() > self._random_fault_probability:
            return
        
        if not available_targets:
            return
        
        # 随机选择目标和故障类型
        target = random.choice(available_targets)
        fault_type = random.choice(list(FaultType))
        
        fault = Fault(
            id=f"random_{int(time.time())}",
            name=f"随机{fault_type.value}故障",
            fault_type=fault_type,
            target_var=target,
            severity=random.uniform(0.3, 0.8),
            duration=random.uniform(30, 300)  # 30秒到5分钟
        )
        
        self.add_fault(fault)
    
    def on(self, event: str, callback: Callable):
        """注册事件回调"""
        if event not in self._callbacks:
            self._callbacks[event] = []
        self._callbacks[event].append(callback)
    
    def _notify(self, event: str, fault: Fault):
        """通知事件"""
        for callback in self._callbacks.get(event, []):
            try:
                callback(fault)
            except Exception:
                pass
    
    def get_status(self) -> dict:
        """获取故障管理器状态"""
        return {
            "active_faults": len(self.get_active_faults()),
            "total_faults": len(self.faults),
            "history_count": len(self.fault_history),
            "random_enabled": self._random_fault_enabled,
            "faults": [
                {
                    "id": f.id,
                    "name": f.name,
                    "type": f.fault_type.value,
                    "target": f.target_var,
                    "severity": f.severity,
                    "duration": f.duration,
                    "elapsed": time.time() - f.start_time
                }
                for f in self.get_active_faults()
            ]
        }


# 预定义故障模板
FAULT_TEMPLATES = {
    "scale_drift": {
        "name": "秤漂移",
        "fault_type": FaultType.DRIFT,
        "params": {"drift_rate": 0.05}
    },
    "scale_stuck": {
        "name": "秤卡死",
        "fault_type": FaultType.STUCK,
        "params": {"stuck_value": 27648 / 2}
    },
    "temp_noise": {
        "name": "温度噪声",
        "fault_type": FaultType.NOISE,
        "params": {"noise_level": 5.0}
    },
    "temp_offset": {
        "name": "温度偏移",
        "fault_type": FaultType.OFFSET,
        "params": {"offset": 10.0}
    },
    "valve_stuck_open": {
        "name": "阀门卡开",
        "fault_type": FaultType.STUCK,
        "params": {"stuck_value": True}
    },
    "valve_stuck_closed": {
        "name": "阀门卡关",
        "fault_type": FaultType.STUCK,
        "params": {"stuck_value": False}
    },
    "sensor_open": {
        "name": "传感器断路",
        "fault_type": FaultType.OPEN,
        "params": {}
    },
    "sensor_short": {
        "name": "传感器短路",
        "fault_type": FaultType.SHORT,
        "params": {"short_value": 27648}
    },
    "tank_leak": {
        "name": "罐泄漏",
        "fault_type": FaultType.LEAK,
        "params": {"leak_rate": 1.0}
    },
    "pipe_blockage": {
        "name": "管道堵塞",
        "fault_type": FaultType.BLOCKAGE,
        "params": {"blockage_pct": 60}
    },
    "intermittent_signal": {
        "name": "信号间歇中断",
        "fault_type": FaultType.INTERMITTENT,
        "params": {"interval": 3.0, "duty": 0.2, "fault_value": 0}
    }
}
