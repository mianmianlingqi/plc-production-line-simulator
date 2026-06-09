"""
Modbus TCP 通信服务器
对外提供 PLC 原始值 (0-27648)，内部通过转换层与仿真引擎的实际值交互
"""
import json
import logging
import threading
from typing import Dict, Any, Optional
from pathlib import Path
import sys

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from sim_engine.converter import (
    convert_states_to_plc_raw,
    convert_commands_to_actual,
    VARIABLE_RANGES
)

logger = logging.getLogger(__name__)

# 尝试导入 pymodbus
try:
    from pymodbus.server import StartTcpServer
    from pymodbus.datastore import (
        ModbusSequentialDataBlock,
        ModbusSlaveContext,
        ModbusServerContext
    )
    from pymodbus.device import ModbusDeviceIdentification
    PYMODBUS_AVAILABLE = True
except ImportError:
    PYMODBUS_AVAILABLE = False
    logger.warning("pymodbus 未安装，Modbus TCP 服务器将使用模拟模式")


class ModbusTcpServer:
    """Modbus TCP 服务器 - 对外提供 PLC 原始值"""
    
    def __init__(self, config_path: str, engine):
        self.config_path = Path(config_path)
        self.io_config = self._load_io_config()
        self.engine = engine
        
        self.running = False
        self._thread: Optional[threading.Thread] = None
        
        # 服务器配置
        self.host = "0.0.0.0"
        self.port = 5020
        self.unit_id = 1
        
        # 数据存储（PLC 原始值）
        self.di_data = [0] * 256  # 数字输入 (位)
        self.do_data = [0] * 256  # 数字输出 (位)
        self.ai_data = [0] * 256  # 模拟量输入 (字) 0-27648
        self.ao_data = [0] * 256  # 模拟量输出 (字) 0-27648
        
        # 变量到寄存器地址的映射
        self._build_address_map()
        
        logger.info(f"Modbus TCP 服务器初始化完成 (pymodbus可用: {PYMODBUS_AVAILABLE})")
    
    def _load_io_config(self) -> dict:
        """加载 I/O 映射配置"""
        with open(self.config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def _build_address_map(self):
        """构建变量到寄存器地址的映射"""
        # 从 io_mapping.json 读取映射关系
        self.di_map = {}  # sim_var -> bit_address
        self.do_map = {}
        self.ai_map = {}  # sim_var -> word_address
        self.ao_map = {}
        
        # 数字输入
        for var_name, cfg in self.io_config.get("digital_inputs", {}).items():
            plc_addr = cfg.get("plc_addr", "")
            sim_var = cfg.get("sim_var", var_name)  # 使用 sim_var 作为键
            if plc_addr.startswith("I"):
                # 解析位地址，如 I0.0 -> 0, I0.1 -> 1, I1.0 -> 8
                try:
                    parts = plc_addr[1:].split(".")
                    byte_addr = int(parts[0])
                    bit_addr = int(parts[1]) if len(parts) > 1 else 0
                    self.di_map[sim_var] = byte_addr * 8 + bit_addr
                except:
                    pass
        
        # 数字输出
        for var_name, cfg in self.io_config.get("digital_outputs", {}).items():
            plc_addr = cfg.get("plc_addr", "")
            sim_var = cfg.get("sim_var", var_name)
            if plc_addr.startswith("Q"):
                try:
                    parts = plc_addr[1:].split(".")
                    byte_addr = int(parts[0])
                    bit_addr = int(parts[1]) if len(parts) > 1 else 0
                    self.do_map[sim_var] = byte_addr * 8 + bit_addr
                except:
                    pass
        
        # 模拟量输入
        for var_name, cfg in self.io_config.get("analog_inputs", {}).items():
            plc_addr = cfg.get("plc_addr", "")
            sim_var = cfg.get("sim_var", var_name)
            if plc_addr.startswith("IW"):
                try:
                    word_addr = int(plc_addr[2:]) // 2  # IW64 -> 32
                    self.ai_map[sim_var] = word_addr
                except:
                    pass
        
        # 模拟量输出
        for var_name, cfg in self.io_config.get("analog_outputs", {}).items():
            plc_addr = cfg.get("plc_addr", "")
            sim_var = cfg.get("sim_var", var_name)
            if plc_addr.startswith("QW"):
                try:
                    word_addr = int(plc_addr[2:]) // 2  # QW64 -> 32
                    self.ao_map[sim_var] = word_addr
                except:
                    pass
    
    def start(self):
        """启动 Modbus TCP 服务器"""
        if self.running:
            logger.warning("Modbus TCP 服务器已在运行")
            return
        
        self.running = True
        self._thread = threading.Thread(target=self._run_server, daemon=True)
        self._thread.start()
        logger.info(f"Modbus TCP 服务器已启动: {self.host}:{self.port}")
    
    def stop(self):
        """停止 Modbus TCP 服务器"""
        self.running = False
        if self._thread:
            self._thread.join(timeout=5.0)
        logger.info("Modbus TCP 服务器已停止")
    
    def _run_server(self):
        """运行服务器"""
        if not PYMODBUS_AVAILABLE:
            # 模拟模式
            logger.info("Modbus TCP 服务器运行在模拟模式")
            while self.running:
                self._update_data()
                threading.Event().wait(0.01)  # 10ms 更新周期
            return
        
        try:
            # 创建数据存储（pymodbus 3.8.x 兼容）
            self.di_block = ModbusSequentialDataBlock(0, self.di_data)
            self.do_block = ModbusSequentialDataBlock(0, self.do_data)
            self.ai_block = ModbusSequentialDataBlock(0, self.ai_data)
            self.ao_block = ModbusSequentialDataBlock(0, self.ao_data)
            
            store = ModbusSlaveContext(
                di=self.di_block,
                co=self.do_block,
                hr=self.ao_block,
                ir=self.ai_block
            )
            
            context = ModbusServerContext(
                slaves=store,
                single=True
            )
            
            # 服务器信息
            identity = ModbusDeviceIdentification()
            identity.VendorName = "PLC Simulation"
            identity.ProductCode = "SIM"
            identity.VendorUrl = "http://plc.simulation"
            identity.ProductName = "产线仿真 Modbus 服务器"
            identity.ModelName = "SIM-1000"
            identity.MajorMinorRevision = "1.0.0"
            
            # 启动服务器（pymodbus 3.8.x 使用 async）
            import asyncio
            from pymodbus.server import StartAsyncTcpServer
            
            async def run_server():
                await StartAsyncTcpServer(
                    context=context,
                    identity=identity,
                    address=(self.host, self.port)
                )
            
            def run_async_server():
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    loop.run_until_complete(run_server())
                finally:
                    loop.close()
            
            server_thread = threading.Thread(target=run_async_server, daemon=True)
            server_thread.start()
            
            # 主循环：更新数据
            while self.running:
                self._update_data()
                threading.Event().wait(0.01)  # 10ms 更新周期
            
        except Exception as e:
            logger.error(f"Modbus TCP 服务器错误: {e}")
    
    def _update_data(self):
        """更新数据（仿真实际值 -> PLC 原始值）"""
        # 从仿真引擎获取实际值
        states = self.engine.get_states()
        
        # 转换为 PLC 原始值
        plc_states = convert_states_to_plc_raw(states)
        
        # 更新数字输入
        for var_name, bit_addr in self.di_map.items():
            if var_name in plc_states and bit_addr < len(self.di_data):
                self.di_data[bit_addr] = 1 if plc_states[var_name] else 0
        
        # 更新模拟量输入
        debug_count = 0
        for var_name, word_addr in self.ai_map.items():
            if var_name in plc_states and word_addr < len(self.ai_data):
                self.ai_data[word_addr] = int(plc_states[var_name])
                if 'silo_S' in var_name and debug_count < 3:
                    logger.debug(f"AI写入: {var_name} -> 地址{word_addr} = {plc_states[var_name]}")
                    debug_count += 1
        
        # 同步到 pymodbus datablock
        if hasattr(self, 'di_block'):
            self.di_block.setValues(1, self.di_data)
        if hasattr(self, 'ai_block'):
            self.ai_block.setValues(1, self.ai_data)
        
        # 读取数字输出（从 pymodbus datablock）
        commands = {}
        if hasattr(self, 'do_block'):
            do_values = self.do_block.getValues(0, len(self.do_data))
            for var_name, bit_addr in self.do_map.items():
                if bit_addr < len(do_values):
                    commands[var_name] = bool(do_values[bit_addr])
        
        # 读取模拟量输出（从 pymodbus datablock）
        if hasattr(self, 'ao_block'):
            ao_values = self.ao_block.getValues(0, len(self.ao_data))
            for var_name, word_addr in self.ao_map.items():
                if word_addr < len(ao_values):
                    commands[var_name] = ao_values[word_addr]
        
        # 转换为实际值并同步到仿真引擎
        actual_commands = convert_commands_to_actual(commands)
        self.engine.set_commands(actual_commands)
    
    def get_status(self) -> dict:
        """获取服务器状态"""
        return {
            "running": self.running,
            "host": self.host,
            "port": self.port,
            "pymodbus_available": PYMODBUS_AVAILABLE,
            "di_count": len(self.di_map),
            "do_count": len(self.do_map),
            "ai_count": len(self.ai_map),
            "ao_count": len(self.ao_map)
        }
