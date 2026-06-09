"""
数据转换模块
负责在实际值（°C, kg, bar, %, rpm 等）和 PLC 原始值（0-27648）之间转换
"""
from typing import Dict, Any

# PLC 模拟量范围
PLC_RAW_MAX = 27648

# 变量量程定义：(变量名, 实际值最小值, 实际值最大值, 单位)
VARIABLE_RANGES = {
    # 料仓料位
    "silo_S01.level_pct": (0, 100, "%"),
    "silo_S02.level_pct": (0, 100, "%"),
    "silo_S03.level_pct": (0, 100, "%"),
    "silo_S04.level_pct": (0, 100, "%"),
    "silo_S05.level_pct": (0, 100, "%"),
    "silo_S06.level_pct": (0, 100, "%"),
    
    # 输送机速度
    "conveyor_C01.speed_pct": (0, 100, "%"),
    "conveyor_C02.speed_pct": (0, 100, "%"),
    "conveyor_C03.speed_pct": (0, 100, "%"),
    "conveyor_C04.speed_pct": (0, 100, "%"),
    "conveyor_C05.speed_pct": (0, 100, "%"),
    "conveyor_C06.speed_pct": (0, 100, "%"),
    
    # 称重
    "scale_W01.weight_kg": (0, 50, "kg"),
    "scale_W02.weight_kg": (0, 50, "kg"),
    "scale_W03.weight_kg": (0, 30, "kg"),
    "scale_W04.weight_kg": (0, 30, "kg"),
    "scale_W05.weight_kg": (0, 10, "kg"),
    "scale_W06.weight_kg": (0, 10, "kg"),
    
    # 反应釜
    "reactor_R01.temp_c": (0, 200, "°C"),
    "reactor_R02.temp_c": (0, 200, "°C"),
    "reactor_R03.temp_c": (0, 200, "°C"),
    "reactor_R01.pressure_bar": (0, 6, "bar"),
    "reactor_R02.pressure_bar": (0, 6, "bar"),
    "reactor_R03.pressure_bar": (0, 6, "bar"),
    "reactor_R01.level_pct": (0, 100, "%"),
    "reactor_R02.level_pct": (0, 100, "%"),
    "reactor_R03.level_pct": (0, 100, "%"),
    "reactor_R01.agitator_sp_rpm": (0, 300, "rpm"),
    "reactor_R02.agitator_sp_rpm": (0, 300, "rpm"),
    "reactor_R03.agitator_sp_rpm": (0, 250, "rpm"),
    
    # 成品罐
    "tank_T01.level_pct": (0, 100, "%"),
    "tank_T02.level_pct": (0, 100, "%"),
    "tank_T03.level_pct": (0, 100, "%"),
    
    # 泵
    "pump_P01.speed_pct": (0, 100, "%"),
    "pump_P02.speed_pct": (0, 100, "%"),
    "pump_P03.speed_pct": (0, 100, "%"),
    
    # 灌装线
    "filling_conveyor.speed_pct": (0, 100, "%"),
    "filling_station.current_weight_g": (0, 5000, "g"),
    "filling_station.target_weight_g": (0, 5000, "g"),
    "filling_conveyor.encoder_pulse": (0, 10000, "pulse"),
}


def actual_to_plc_raw(var_name: str, actual_value: float) -> int:
    """
    将实际值转换为 PLC 原始值 (0-27648)
    
    Args:
        var_name: 变量名
        actual_value: 实际值
    
    Returns:
        PLC 原始值 (0-27648)
    """
    if var_name not in VARIABLE_RANGES:
        # 未知变量，尝试直接转换
        return int(actual_value)
    
    min_val, max_val, _ = VARIABLE_RANGES[var_name]
    
    # 线性转换：PLC = (actual - min) / (max - min) * 27648
    if max_val == min_val:
        return 0
    
    ratio = (actual_value - min_val) / (max_val - min_val)
    ratio = max(0.0, min(1.0, ratio))  # 限制在 0-1 范围内
    
    return int(ratio * PLC_RAW_MAX)


def plc_raw_to_actual(var_name: str, plc_raw: int) -> float:
    """
    将 PLC 原始值 (0-27648) 转换为实际值
    
    Args:
        var_name: 变量名
        plc_raw: PLC 原始值 (0-27648)
    
    Returns:
        实际值
    """
    if var_name not in VARIABLE_RANGES:
        # 未知变量，尝试直接转换
        return float(plc_raw)
    
    min_val, max_val, _ = VARIABLE_RANGES[var_name]
    
    # 线性转换：actual = min + (PLC / 27648) * (max - min)
    ratio = plc_raw / PLC_RAW_MAX
    ratio = max(0.0, min(1.0, ratio))  # 限制在 0-1 范围内
    
    return min_val + ratio * (max_val - min_val)


def convert_states_to_plc_raw(states: Dict[str, Any]) -> Dict[str, int]:
    """
    将所有状态变量从实际值转换为 PLC 原始值
    
    Args:
        states: 状态字典（实际值）
    
    Returns:
        状态字典（PLC 原始值）
    """
    plc_states = {}
    
    for var_name, value in states.items():
        if isinstance(value, bool):
            # 布尔量不转换
            plc_states[var_name] = value
        elif isinstance(value, (int, float)):
            # 模拟量转换
            plc_states[var_name] = actual_to_plc_raw(var_name, value)
        else:
            # 其他类型不转换
            plc_states[var_name] = value
    
    return plc_states


def convert_commands_to_actual(commands: Dict[str, Any]) -> Dict[str, Any]:
    """
    将所有命令从 PLC 原始值转换为实际值
    
    Args:
        commands: 命令字典（PLC 原始值）
    
    Returns:
        命令字典（实际值）
    """
    actual_commands = {}
    
    for var_name, value in commands.items():
        if isinstance(value, bool):
            # 布尔量不转换
            actual_commands[var_name] = value
        elif isinstance(value, (int, float)):
            # 模拟量转换
            actual_commands[var_name] = plc_raw_to_actual(var_name, int(value))
        else:
            # 其他类型不转换
            actual_commands[var_name] = value
    
    return actual_commands


def get_variable_unit(var_name: str) -> str:
    """获取变量的单位"""
    if var_name in VARIABLE_RANGES:
        return VARIABLE_RANGES[var_name][2]
    return ""


def get_variable_range(var_name: str) -> tuple:
    """获取变量的量程 (min, max, unit)"""
    if var_name in VARIABLE_RANGES:
        return VARIABLE_RANGES[var_name]
    return (0, 0, "")
