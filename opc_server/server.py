"""
OPC UA 通信服务器
对外提供 PLC 原始值 (0-27648)，内部通过转换层与仿真引擎的实际值交互
"""
import asyncio
import json
import logging
from pathlib import Path
from typing import Dict, Any, Optional
import threading
import sys

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from sim_engine.converter import (
    convert_states_to_plc_raw,
    convert_commands_to_actual,
    VARIABLE_RANGES
)

logger = logging.getLogger(__name__)

# 尝试导入 asyncua
try:
    from asyncua import Server, ua
    ASYNCUA_AVAILABLE = True
except ImportError:
    ASYNCUA_AVAILABLE = False
    logger.warning("asyncua 未安装，OPC UA 服务器将使用模拟模式")


class OpcUaServer:
    """OPC UA 服务器 - 对外提供 PLC 原始值"""
    
    def __init__(self, config_path: str, engine):
        self.config_path = Path(config_path)
        self.io_config = self._load_io_config()
        self.engine = engine
        
        self.server: Optional[Any] = None
        self.nodes: Dict[str, Any] = {}
        self.running = False
        
        self._thread: Optional[threading.Thread] = None
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        
        # 服务器配置
        self.endpoint = "opc.tcp://0.0.0.0:4840/freeopcua/server/"
        self.uri = "http://plc.simulation.server"
        self.idx = 1
        
        # 变量到节点 ID 的映射
        self.di_nodes = {}
        self.do_nodes = {}
        self.ai_nodes = {}
        self.ao_nodes = {}
        
        logger.info(f"OPC UA 服务器初始化完成 (asyncua可用: {ASYNCUA_AVAILABLE})")
    
    def _load_io_config(self) -> dict:
        """加载 I/O 映射配置"""
        with open(self.config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def start(self):
        """启动 OPC UA 服务器"""
        if self.running:
            logger.warning("OPC UA 服务器已在运行")
            return
        
        self.running = True
        self._thread = threading.Thread(target=self._run_server, daemon=True)
        self._thread.start()
        logger.info("OPC UA 服务器已启动")
    
    def stop(self):
        """停止 OPC UA 服务器"""
        if not self.running:
            return
        
        self.running = False
        if self._loop:
            self._loop.call_soon_threadsafe(self._loop.stop)
        if self._thread:
            self._thread.join(timeout=5.0)
        logger.info("OPC UA 服务器已停止")
    
    def _run_server(self):
        """运行服务器（在新线程中）"""
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        
        try:
            self._loop.run_until_complete(self._server_task())
        except Exception as e:
            logger.error(f"OPC UA 服务器错误: {e}")
        finally:
            self._loop.close()
    
    async def _server_task(self):
        """OPC UA 服务器主任务"""
        if not ASYNCUA_AVAILABLE:
            # 模拟模式
            logger.info("OPC UA 服务器运行在模拟模式")
            while self.running:
                await asyncio.sleep(0.01)
            return
        
        # 创建服务器
        self.server = Server()
        await self.server.init()
        self.server.set_endpoint(self.endpoint)
        
        # 设置服务器名称
        self.server.name = "PLC产线仿真服务器"
        
        # 注册命名空间
        self.idx = await self.server.register_namespace(self.uri)
        
        # 创建节点结构
        await self._create_nodes()
        
        # 启动服务器
        async with self.server:
            logger.info(f"OPC UA 服务器已启动: {self.endpoint}")
            
            while self.running:
                # 更新仿真数据到 OPC UA 节点
                await self._update_opcua_data()
                
                # 从 OPC UA 读取控制命令
                self._read_opcua_commands()
                
                await asyncio.sleep(0.01)  # 10ms 更新周期
    
    async def _create_nodes(self):
        """创建 OPC UA 节点结构"""
        if not self.server:
            return
        
        # 获取 Objects 节点
        objects = self.server.nodes.objects
        
        # 创建根节点
        root = await objects.add_object(self.idx, "SimData")
        
        # 创建各分组节点
        groups = {
            "DigitalInputs": "DI",
            "DigitalOutputs": "DO",
            "AnalogInputs": "AI",
            "AnalogOutputs": "AO",
            "Status": "ST"
        }
        
        for group_name, group_id in groups.items():
            group_node = await root.add_object(self.idx, group_name)
            self.nodes[group_id] = {"_node": group_node, "_vars": {}}
        
        # 创建数字输入变量
        di_config = self.io_config.get("digital_inputs", {})
        for var_name, var_cfg in di_config.items():
            sim_var = var_cfg.get("sim_var", var_name)
            node = await self.nodes["DI"]["_node"].add_variable(
                self.idx, var_name, False
            )
            await node.set_writable()
            self.nodes["DI"]["_vars"][var_name] = node
            self.di_nodes[sim_var] = node  # 使用 sim_var 作为键
        
        # 创建数字输出变量
        do_config = self.io_config.get("digital_outputs", {})
        for var_name, var_cfg in do_config.items():
            sim_var = var_cfg.get("sim_var", var_name)
            node = await self.nodes["DO"]["_node"].add_variable(
                self.idx, var_name, False
            )
            await node.set_writable()
            self.nodes["DO"]["_vars"][var_name] = node
            self.do_nodes[sim_var] = node  # 使用 sim_var 作为键
        
        # 创建模拟量输入变量（PLC 原始值 0-27648）
        ai_config = self.io_config.get("analog_inputs", {})
        for var_name, var_cfg in ai_config.items():
            sim_var = var_cfg.get("sim_var", var_name)
            node = await self.nodes["AI"]["_node"].add_variable(
                self.idx, var_name, 0
            )
            await node.set_writable()
            self.nodes["AI"]["_vars"][var_name] = node
            self.ai_nodes[sim_var] = node  # 使用 sim_var 作为键
        
        # 创建模拟量输出变量（PLC 原始值 0-27648）
        ao_config = self.io_config.get("analog_outputs", {})
        for var_name, var_cfg in ao_config.items():
            sim_var = var_cfg.get("sim_var", var_name)
            node = await self.nodes["AO"]["_node"].add_variable(
                self.idx, var_name, 0
            )
            await node.set_writable()
            self.nodes["AO"]["_vars"][var_name] = node
            self.ao_nodes[sim_var] = node  # 使用 sim_var 作为键
        
        # 创建状态变量
        status_vars = {
            "SimRunning": False,
            "SimTime": 0.0,
            "CycleCount": 0,
            "FaultCount": 0
        }
        for var_name, default_value in status_vars.items():
            node = await self.nodes["ST"]["_node"].add_variable(
                self.idx, var_name, default_value
            )
            await node.set_writable()
            self.nodes["ST"]["_vars"][var_name] = node
        
        logger.info(f"OPC UA 节点创建完成: DI={len(di_config)}, DO={len(do_config)}, "
                   f"AI={len(ai_config)}, AO={len(ao_config)}")
    
    async def _update_opcua_data(self):
        """更新 OPC UA 数据（仿真实际值 -> PLC 原始值）"""
        if not self.nodes:
            return
        
        # 从仿真引擎获取实际值
        states = self.engine.get_states()
        
        # 转换为 PLC 原始值
        plc_states = convert_states_to_plc_raw(states)
        
        # 更新数字输入
        for sim_var, node in self.di_nodes.items():
            if sim_var in plc_states:
                value = bool(plc_states[sim_var])
                try:
                    await node.write_value(value)
                except Exception as e:
                    pass
        
        # 更新模拟量输入
        for sim_var, node in self.ai_nodes.items():
            if sim_var in plc_states:
                value = int(plc_states[sim_var])
                value = max(0, min(27648, value))
                try:
                    await node.write_value(value)
                except Exception as e:
                    pass
        
        # 更新状态
        status = self.engine.get_status()
        if "SimRunning" in self.nodes.get("ST", {}).get("_vars", {}):
            try:
                await self.nodes["ST"]["_vars"]["SimRunning"].write_value(status["running"])
            except:
                pass
        if "SimTime" in self.nodes.get("ST", {}).get("_vars", {}):
            try:
                await self.nodes["ST"]["_vars"]["SimTime"].write_value(status["sim_time"])
            except:
                pass
        if "CycleCount" in self.nodes.get("ST", {}).get("_vars", {}):
            try:
                await self.nodes["ST"]["_vars"]["CycleCount"].write_value(status["cycle_count"])
            except:
                pass
        if "FaultCount" in self.nodes.get("ST", {}).get("_vars", {}):
            try:
                await self.nodes["ST"]["_vars"]["FaultCount"].write_value(status["faults"]["active_faults"])
            except:
                pass
        
        # 更新状态
        status = self.engine.get_status()
        if "SimRunning" in self.nodes.get("ST", {}).get("_vars", {}):
            try:
                self.nodes["ST"]["_vars"]["SimRunning"].write_value(status["running"])
            except:
                pass
        if "SimTime" in self.nodes.get("ST", {}).get("_vars", {}):
            try:
                self.nodes["ST"]["_vars"]["SimTime"].write_value(status["sim_time"])
            except:
                pass
        if "CycleCount" in self.nodes.get("ST", {}).get("_vars", {}):
            try:
                self.nodes["ST"]["_vars"]["CycleCount"].write_value(status["cycle_count"])
            except:
                pass
        if "FaultCount" in self.nodes.get("ST", {}).get("_vars", {}):
            try:
                self.nodes["ST"]["_vars"]["FaultCount"].write_value(status["faults"]["active_faults"])
            except:
                pass
    
    def _read_opcua_commands(self):
        """从 OPC UA 读取控制命令（PLC 原始值 -> 仿真实际值）"""
        # 这里简化处理，实际应该异步读取
        pass
    
    async def _safe_write(self, node, value):
        """安全写入节点值"""
        try:
            await node.write_value(value)
        except Exception as e:
            logger.debug(f"写入节点失败: {e}")
    
    def get_status(self) -> dict:
        """获取服务器状态"""
        return {
            "running": self.running,
            "endpoint": self.endpoint,
            "asyncua_available": ASYNCUA_AVAILABLE,
            "node_count": sum(len(g.get("_vars", {})) for g in self.nodes.values() if isinstance(g, dict))
        }


class MockOpcUaServer:
    """OPC UA 模拟服务器（用于测试）"""
    
    def __init__(self, engine):
        self.engine = engine
        self.running = False
        self.data: Dict[str, Any] = {}
    
    def start(self):
        """启动模拟服务器"""
        self.running = True
        logger.info("OPC UA 模拟服务器已启动")
    
    def stop(self):
        """停止模拟服务器"""
        self.running = False
        logger.info("OPC UA 模拟服务器已停止")
    
    def update(self):
        """更新数据"""
        if not self.running:
            return
        
        # 从仿真引擎获取状态
        self.data = self.engine.get_states()
    
    def get_value(self, key: str) -> Any:
        """获取变量值"""
        return self.data.get(key)
    
    def set_value(self, key: str, value: Any):
        """设置变量值"""
        self.data[key] = value
        # 同步到仿真引擎
        self.engine.set_commands({key: value})
    
    def get_status(self) -> dict:
        """获取服务器状态"""
        return {
            "running": self.running,
            "endpoint": "mock://opcua",
            "asyncua_available": False,
            "node_count": 0
        }
