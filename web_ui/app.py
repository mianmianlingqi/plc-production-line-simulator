"""
Web 可视化仪表盘
直接显示仿真引擎的实际值（°C, kg, bar, % 等）
"""
import json
import logging
import time
from pathlib import Path
from flask import Flask, render_template, jsonify, request
from typing import Any

logger = logging.getLogger(__name__)


class DashboardApp:
    """仪表盘 Web 应用"""
    
    def __init__(self, engine, opc_server, modbus_server):
        self.engine = engine
        self.opc_server = opc_server
        self.modbus_server = modbus_server
        
        # 创建 Flask 应用
        template_dir = Path(__file__).parent / "templates"
        static_dir = Path(__file__).parent / "static"
        
        self.app = Flask(
            __name__,
            template_folder=str(template_dir),
            static_folder=str(static_dir)
        )
        
        self._setup_routes()
        logger.info("Web 仪表盘初始化完成")
    
    def _setup_routes(self):
        """设置路由"""
        
        @self.app.route("/")
        def index():
            """主页"""
            return render_template("index.html")
        
        @self.app.route("/api/status")
        def api_status():
            """获取系统状态"""
            return jsonify({
                "engine": self.engine.get_status(),
                "opc_server": self.opc_server.get_status(),
                "modbus_server": self.modbus_server.get_status()
            })
        
        @self.app.route("/api/states")
        def api_states():
            """获取仿真状态（实际值）"""
            return jsonify(self.engine.get_states())
        
        @self.app.route("/api/history")
        def api_history():
            """获取历史记录"""
            last_n = request.args.get("n", 100, type=int)
            return jsonify(self.engine.get_history(last_n))
        
        @self.app.route("/api/control", methods=["POST"])
        def api_control():
            """控制仿真"""
            data = request.get_json()
            action = data.get("action")
            
            if action == "start":
                self.engine.start()
                return jsonify({"success": True, "message": "仿真已启动"})
            elif action == "stop":
                self.engine.stop()
                return jsonify({"success": True, "message": "仿真已停止"})
            elif action == "pause":
                self.engine.pause()
                return jsonify({"success": True, "message": "仿真已暂停"})
            elif action == "resume":
                self.engine.resume()
                return jsonify({"success": True, "message": "仿真已恢复"})
            elif action == "reset":
                self.engine.reset()
                return jsonify({"success": True, "message": "仿真已重置"})
            else:
                return jsonify({"success": False, "message": f"未知操作: {action}"}), 400
        
        @self.app.route("/api/commands", methods=["POST"])
        def api_commands():
            """设置控制命令（实际值）"""
            data = request.get_json()
            self.engine.set_commands(data)
            return jsonify({"success": True})
        
        @self.app.route("/api/faults", methods=["GET"])
        def api_get_faults():
            """获取故障列表"""
            return jsonify(self.engine.fault_manager.get_status())
        
        @self.app.route("/api/faults", methods=["POST"])
        def api_inject_fault():
            """注入故障"""
            data = request.get_json()
            fault_id = self.engine.inject_fault(
                fault_id=data.get("id", f"fault_{int(time.time())}"),
                fault_type=data.get("type"),
                target=data.get("target"),
                severity=data.get("severity", 1.0),
                duration=data.get("duration", -1),
                **data.get("params", {})
            )
            if fault_id:
                return jsonify({"success": True, "fault_id": fault_id})
            return jsonify({"success": False, "message": "故障注入失败"}), 400
        
        @self.app.route("/api/faults/<fault_id>", methods=["DELETE"])
        def api_clear_fault(fault_id):
            """清除故障"""
            success = self.engine.clear_fault(fault_id)
            return jsonify({"success": success})
        
        @self.app.route("/api/faults/clear_all", methods=["POST"])
        def api_clear_all_faults():
            """清除所有故障"""
            self.engine.clear_all_faults()
            return jsonify({"success": True})
        
        @self.app.route("/api/faults/random", methods=["POST"])
        def api_random_faults():
            """启用/禁用随机故障"""
            data = request.get_json()
            enabled = data.get("enabled", False)
            probability = data.get("probability", 0.001)
            
            if enabled:
                self.engine.enable_random_faults(probability)
            else:
                self.engine.disable_random_faults()
            
            return jsonify({"success": True, "enabled": enabled})
        
        @self.app.route("/api/recipes")
        def api_recipes():
            """获取配方列表"""
            return jsonify(self.engine.get_recipes())
        
        @self.app.route("/api/snapshot")
        def api_snapshot():
            """获取当前快照"""
            return jsonify(self.engine.export_snapshot())
        
        @self.app.route("/api/export_csv", methods=["POST"])
        def api_export_csv():
            """导出历史记录为 CSV"""
            data = request.get_json()
            filepath = data.get("filepath", "history.csv")
            self.engine.export_history_csv(filepath)
            return jsonify({"success": True, "filepath": filepath})
    
    def run(self, host: str = "0.0.0.0", port: int = 8080, debug: bool = False):
        """运行 Web 服务器"""
        logger.info(f"Web 仪表盘启动: http://{host}:{port}")
        # threaded=True 确保静态文件和 API 请求不会互相阻塞
        self.app.run(host=host, port=port, debug=debug, use_reloader=False, threaded=True)
