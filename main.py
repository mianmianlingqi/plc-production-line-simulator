#!/usr/bin/env python3
"""
PLC 产线仿真系统 - 主入口

功能：
- 运行产线物理仿真引擎（内部使用实际值）
- 启动 OPC UA 服务器（对外提供 PLC 原始值 0-27648）
- 启动 Modbus TCP 服务器（对外提供 PLC 原始值 0-27648）
- 启动 Web 可视化仪表盘（显示实际值）

使用方法：
    python main.py
    python main.py --no-opcua --no-modbus  # 仅启动仿真和 Web
    python main.py --port 8080             # 指定 Web 端口
"""

import argparse
import logging
import signal
import sys
import time
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from sim_engine import SimulationEngine
from opc_server import OpcUaServer, MockOpcUaServer
from modbus_server import ModbusTcpServer
from web_ui import DashboardApp

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(name)s] %(levelname)s: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger("main")


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description="PLC 产线仿真系统",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例：
  python main.py                              # 启动所有服务
  python main.py --no-opcua --no-modbus       # 仅启动仿真和 Web
  python main.py --web-port 8080              # 指定 Web 端口
  python main.py --config config/line_config.json
        """
    )
    
    parser.add_argument(
        "--config",
        type=str,
        default="config/line_config.json",
        help="产线配置文件路径 (默认: config/line_config.json)"
    )
    
    parser.add_argument(
        "--io-config",
        type=str,
        default="config/io_mapping.json",
        help="I/O 映射配置文件路径 (默认: config/io_mapping.json)"
    )
    
    parser.add_argument(
        "--web-port",
        type=int,
        default=8080,
        help="Web 仪表盘端口 (默认: 8080)"
    )
    
    parser.add_argument(
        "--web-host",
        type=str,
        default="0.0.0.0",
        help="Web 仪表盘绑定地址 (默认: 0.0.0.0)"
    )
    
    parser.add_argument(
        "--no-opcua",
        action="store_true",
        help="不启动 OPC UA 服务器"
    )
    
    parser.add_argument(
        "--no-modbus",
        action="store_true",
        help="不启动 Modbus TCP 服务器"
    )
    
    parser.add_argument(
        "--no-web",
        action="store_true",
        help="不启动 Web 仪表盘"
    )
    
    parser.add_argument(
        "--debug",
        action="store_true",
        help="启用调试模式"
    )
    
    return parser.parse_args()


class SimulationSystem:
    """仿真系统管理器"""
    
    def __init__(self, args):
        self.args = args
        self.engine = None
        self.opc_server = None
        self.modbus_server = None
        self.web_app = None
        self.running = False
    
    def initialize(self):
        """初始化所有组件"""
        logger.info("=" * 60)
        logger.info("PLC 产线仿真系统初始化")
        logger.info("=" * 60)
        
        # 检查配置文件
        config_path = Path(self.args.config)
        io_config_path = Path(self.args.io_config)
        
        if not config_path.exists():
            logger.error(f"配置文件不存在: {config_path}")
            return False
        
        if not io_config_path.exists():
            logger.error(f"I/O 配置文件不存在: {io_config_path}")
            return False
        
        # 初始化仿真引擎
        logger.info("初始化仿真引擎...")
        self.engine = SimulationEngine(str(config_path))
        
        # 初始化 OPC UA 服务器
        if not self.args.no_opcua:
            logger.info("初始化 OPC UA 服务器...")
            self.opc_server = OpcUaServer(str(io_config_path), self.engine)
        else:
            logger.info("OPC UA 服务器已禁用")
            self.opc_server = MockOpcUaServer(self.engine)
        
        # 初始化 Modbus TCP 服务器
        if not self.args.no_modbus:
            logger.info("初始化 Modbus TCP 服务器...")
            self.modbus_server = ModbusTcpServer(str(io_config_path), self.engine)
        else:
            logger.info("Modbus TCP 服务器已禁用")
            class MockModbusServer:
                def __init__(self):
                    self.running = False
                def start(self):
                    self.running = True
                def stop(self):
                    self.running = False
                def get_status(self):
                    return {"running": self.running, "disabled": True}
            self.modbus_server = MockModbusServer()
        
        # 初始化 Web 应用
        if not self.args.no_web:
            logger.info("初始化 Web 仪表盘...")
            self.web_app = DashboardApp(self.engine, self.opc_server, self.modbus_server)
        else:
            logger.info("Web 仪表盘已禁用")
        
        logger.info("初始化完成")
        return True
    
    def start(self):
        """启动所有服务"""
        logger.info("=" * 60)
        logger.info("启动服务")
        logger.info("=" * 60)
        
        self.running = True
        
        # 启动仿真引擎
        logger.info("启动仿真引擎...")
        self.engine.start()
        
        # 启动 OPC UA 服务器
        if self.opc_server:
            logger.info("启动 OPC UA 服务器...")
            self.opc_server.start()
        
        # 启动 Modbus TCP 服务器
        if self.modbus_server and hasattr(self.modbus_server, 'start'):
            logger.info("启动 Modbus TCP 服务器...")
            self.modbus_server.start()
        
        # 打印访问信息
        if self.web_app and not self.args.no_web:
            logger.info("=" * 60)
            logger.info(f"Web 仪表盘地址: http://localhost:{self.args.web_port}")
            logger.info("=" * 60)
        
        logger.info("所有服务已启动")
    
    def run(self):
        """运行主循环"""
        try:
            if self.web_app and not self.args.no_web:
                # 启动 Web 服务器（阻塞）
                self.web_app.run(
                    host=self.args.web_host,
                    port=self.args.web_port,
                    debug=self.args.debug
                )
            else:
                # 无 Web 服务器，使用简单循环
                logger.info("按 Ctrl+C 停止...")
                while self.running:
                    time.sleep(1)
                    status = self.engine.get_status()
                    if status["cycle_count"] % 1000 == 0:
                        logger.info(f"仿真运行中... 周期: {status['cycle_count']}, "
                                   f"时间: {status['sim_time']:.1f}s")
        except KeyboardInterrupt:
            logger.info("收到中断信号")
        finally:
            self.stop()
    
    def stop(self):
        """停止所有服务"""
        logger.info("停止服务...")
        self.running = False
        
        if self.engine:
            self.engine.stop()
        
        if self.opc_server:
            self.opc_server.stop()
        
        if self.modbus_server and hasattr(self.modbus_server, 'stop'):
            self.modbus_server.stop()
        
        logger.info("所有服务已停止")


def signal_handler(signum, frame):
    """信号处理"""
    logger.info(f"收到信号 {signum}")
    sys.exit(0)


def main():
    """主函数"""
    args = parse_args()
    
    # 设置信号处理
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # 创建并运行系统
    system = SimulationSystem(args)
    
    if not system.initialize():
        logger.error("初始化失败")
        sys.exit(1)
    
    system.start()
    system.run()


if __name__ == "__main__":
    main()
