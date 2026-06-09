"""
仿真引擎核心 - 主循环和状态管理
所有状态变量使用实际值（°C, kg, bar, %, rpm, L/min 等）
通信层（Modbus/OPC UA）负责转换为 PLC 原始值 0-27648
"""
import json
import time
import threading
import logging
from pathlib import Path
from typing import Dict, Any, Optional, List
from collections import deque

from .stations import (
    RawMaterialStorage, WeighingBatching, MixingReaction,
    ProductStorage, FillingLine, LabelingInspection,
    PalletizingStation, SafetySystem
)
from .faults import FaultManager, Fault, FaultType, FAULT_TEMPLATES

logger = logging.getLogger(__name__)

# PLC 模拟量范围
PLC_RAW_MAX = 27648


class SimulationEngine:
    """产线仿真引擎"""
    
    def __init__(self, config_path: str):
        self.config_path = Path(config_path)
        self.config = self._load_config()
        
        # 仿真状态
        self.running = False
        self.paused = False
        self.sim_time = 0.0
        self.real_time_start = 0.0
        self.cycle_count = 0
        self.cycle_time_ms = self.config.get("simulation", {}).get("cycle_time_ms", 10)
        
        # 工站实例
        stations_cfg = self.config.get("stations", {})
        self.raw_storage = RawMaterialStorage(stations_cfg.get("raw_material_storage", {}))
        self.weighing = WeighingBatching(stations_cfg.get("weighing_batching", {}))
        self.reaction = MixingReaction(stations_cfg.get("mixing_reaction", {}))
        self.product_storage = ProductStorage(stations_cfg.get("product_storage", {}))
        self.filling = FillingLine(stations_cfg.get("filling_line", {}))
        self.labeling = LabelingInspection(stations_cfg.get("labeling_inspection", {}))
        self.palletizing = PalletizingStation(stations_cfg.get("palletizing", {}))
        self.safety = SafetySystem()
        
        # 故障管理
        self.fault_manager = FaultManager()
        
        # 状态存储
        self.states: Dict[str, Any] = {}
        self.commands: Dict[str, Any] = {}
        self._lock = threading.Lock()
        
        # 历史记录
        history_size = self.config.get("simulation", {}).get("history_size", 3600)
        self.history: deque = deque(maxlen=history_size)
        
        # 线程
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        
        logger.info(f"仿真引擎初始化完成，周期: {self.cycle_time_ms}ms")
    
    def _load_config(self) -> dict:
        """加载配置文件"""
        with open(self.config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def start(self):
        """启动仿真"""
        if self.running:
            logger.warning("仿真已在运行")
            return
        
        self.running = True
        self._stop_event.clear()
        self.real_time_start = time.time()
        
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()
        logger.info("仿真引擎已启动")
    
    def stop(self):
        """停止仿真"""
        if not self.running:
            return
        
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=5.0)
        
        self.running = False
        logger.info("仿真引擎已停止")
    
    def pause(self):
        """暂停仿真"""
        self.paused = True
        logger.info("仿真已暂停")
    
    def resume(self):
        """恢复仿真"""
        self.paused = False
        logger.info("仿真已恢复")
    
    def reset(self):
        """重置仿真"""
        self.stop()
        self.sim_time = 0.0
        self.cycle_count = 0
        self.states.clear()
        self.commands.clear()
        self.history.clear()
        self.fault_manager.clear_all_faults()
        logger.info("仿真已重置")
    
    def _run_loop(self):
        """主循环"""
        cycle_time_s = self.cycle_time_ms / 1000.0
        next_cycle_time = time.time()
        
        while not self._stop_event.is_set():
            cycle_start = time.time()
            
            if not self.paused:
                self._update_cycle(cycle_time_s)
            
            # 精确定时
            next_cycle_time += cycle_time_s
            sleep_time = next_cycle_time - time.time()
            if sleep_time > 0:
                time.sleep(sleep_time)
            else:
                # 超时，跳过等待
                next_cycle_time = time.time()
    
    def _update_cycle(self, dt: float):
        """执行一个仿真周期"""
        with self._lock:
            self.sim_time += dt
            self.cycle_count += 1
            
            # 更新各工站
            new_states = {}
            
            # 原料仓储
            new_states.update(self.raw_storage.update(dt, self.commands))
            
            # 称重配料
            new_states.update(self.weighing.update(dt, self.commands))
            
            # 混合反应
            new_states.update(self.reaction.update(dt, self.commands))
            
            # 成品暂存
            new_states.update(self.product_storage.update(dt, self.commands))
            
            # 灌装线
            new_states.update(self.filling.update(dt, self.commands))
            
            # 贴标检测
            new_states.update(self.labeling.update(dt, self.commands))
            
            # 码垛入库
            new_states.update(self.palletizing.update(dt, self.commands))
            
            # 安全系统
            new_states.update(self.safety.update(dt, self.commands))
            
            # 应用故障
            self.states = self.fault_manager.apply_faults(new_states)
            
            # 记录历史
            if self.cycle_count % 10 == 0:  # 每10个周期记录一次
                self.history.append({
                    "time": self.sim_time,
                    "states": self.states.copy()
                })
            
            # 随机故障检查
            available_targets = list(self.states.keys())
            self.fault_manager.check_random_faults(available_targets)
    
    def get_states(self) -> Dict[str, Any]:
        """获取当前状态（线程安全）"""
        with self._lock:
            return self.states.copy()
    
    def set_commands(self, commands: Dict[str, Any]):
        """设置控制命令"""
        with self._lock:
            self.commands.update(commands)
    
    def get_command(self, key: str, default: Any = None) -> Any:
        """获取单个命令"""
        with self._lock:
            return self.commands.get(key, default)
    
    def get_history(self, last_n: int = 100) -> List[dict]:
        """获取历史记录"""
        with self._lock:
            return list(self.history)[-last_n:]
    
    def get_status(self) -> dict:
        """获取引擎状态"""
        return {
            "running": self.running,
            "paused": self.paused,
            "sim_time": self.sim_time,
            "cycle_count": self.cycle_count,
            "cycle_time_ms": self.cycle_time_ms,
            "state_count": len(self.states),
            "command_count": len(self.commands),
            "history_size": len(self.history),
            "faults": self.fault_manager.get_status()
        }
    
    # ========== 故障注入接口 ==========
    
    def inject_fault(self, fault_id: str, fault_type: str, target: str, 
                     severity: float = 1.0, duration: float = -1, **params) -> str:
        """注入故障"""
        try:
            ft = FaultType(fault_type)
        except ValueError:
            logger.error(f"未知故障类型: {fault_type}")
            return ""
        
        fault = Fault(
            id=fault_id,
            name=f"手动注入: {fault_type}",
            fault_type=ft,
            target_var=target,
            severity=severity,
            duration=duration,
            params=params
        )
        return self.fault_manager.add_fault(fault)
    
    def inject_fault_from_template(self, template_name: str, target: str, 
                                    severity: float = 1.0) -> str:
        """从模板注入故障"""
        if template_name not in FAULT_TEMPLATES:
            logger.error(f"未知故障模板: {template_name}")
            return ""
        
        template = FAULT_TEMPLATES[template_name]
        fault = Fault(
            id=f"{template_name}_{int(time.time())}",
            name=template["name"],
            fault_type=template["fault_type"],
            target_var=target,
            severity=severity,
            params=template.get("params", {}).copy()
        )
        return self.fault_manager.add_fault(fault)
    
    def clear_fault(self, fault_id: str) -> bool:
        """清除故障"""
        return self.fault_manager.remove_fault(fault_id)
    
    def clear_all_faults(self):
        """清除所有故障"""
        self.fault_manager.clear_all_faults()
    
    def enable_random_faults(self, probability: float = 0.001):
        """启用随机故障"""
        self.fault_manager.enable_random_faults(probability)
    
    def disable_random_faults(self):
        """禁用随机故障"""
        self.fault_manager.disable_random_faults()
    
    # ========== 配方管理 ==========
    
    def get_recipes(self) -> dict:
        """获取配方列表"""
        return self.config.get("recipes", {})
    
    def get_recipe(self, recipe_id: str) -> Optional[dict]:
        """获取指定配方"""
        return self.config.get("recipes", {}).get(recipe_id)
    
    # ========== 数据导出 ==========
    
    def export_snapshot(self) -> dict:
        """导出当前快照"""
        return {
            "timestamp": time.time(),
            "sim_time": self.sim_time,
            "states": self.get_states(),
            "commands": self.commands.copy(),
            "status": self.get_status()
        }
    
    def export_history_csv(self, filepath: str):
        """导出历史记录为 CSV"""
        import csv
        
        if not self.history:
            logger.warning("无历史记录可导出")
            return
        
        # 收集所有变量名
        all_vars = set()
        for record in self.history:
            all_vars.update(record["states"].keys())
        
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["time"] + sorted(all_vars))
            
            for record in self.history:
                row = [record["time"]]
                for var in sorted(all_vars):
                    row.append(record["states"].get(var, ""))
                writer.writerow(row)
        
        logger.info(f"历史记录已导出: {filepath}")
