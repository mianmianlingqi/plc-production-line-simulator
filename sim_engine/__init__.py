"""
仿真引擎模块
"""
from .core import SimulationEngine
from .faults import FaultManager, Fault, FaultType, FAULT_TEMPLATES
from .physics import (
    PIDController, FirstOrderLag, TransportDelay, NoiseGenerator,
    TankModel, ReactorModel, ConveyorModel, ScaleModel,
    GateValveModel, PumpModel, RobotModel
)
from .stations import (
    RawMaterialStorage, WeighingBatching, MixingReaction,
    ProductStorage, FillingLine, LabelingInspection,
    PalletizingStation, SafetySystem
)
from .converter import (
    actual_to_plc_raw,
    plc_raw_to_actual,
    convert_states_to_plc_raw,
    convert_commands_to_actual,
    VARIABLE_RANGES,
    PLC_RAW_MAX
)

__all__ = [
    "SimulationEngine",
    "FaultManager", "Fault", "FaultType", "FAULT_TEMPLATES",
    "PIDController", "FirstOrderLag", "TransportDelay", "NoiseGenerator",
    "TankModel", "ReactorModel", "ConveyorModel", "ScaleModel",
    "GateValveModel", "PumpModel", "RobotModel",
    "RawMaterialStorage", "WeighingBatching", "MixingReaction",
    "ProductStorage", "FillingLine", "LabelingInspection",
    "PalletizingStation", "SafetySystem",
    "actual_to_plc_raw", "plc_raw_to_actual",
    "convert_states_to_plc_raw", "convert_commands_to_actual",
    "VARIABLE_RANGES", "PLC_RAW_MAX"
]

__version__ = "1.0.0"
