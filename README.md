# PLC 产线仿真系统

一个用于测试 AI 模型 PLC 编程能力的**外部产线仿真模块**。通过 OPC UA / Modbus TCP 与 PLC 程序交互，模拟真实产线的物理行为。

## 功能特性

### 🏭 完整的产线仿真
- **原料仓储**：6 个料仓 + 6 条输送机，模拟料位检测和输送控制
- **称重配料**：6 台高精度秤 + 双速进料阀，模拟落差补偿和稳定判断
- **混合反应**：3 个反应釜，模拟温度/压力 PID 控制、搅拌、加热/冷却
- **成品暂存**：3 个成品罐 + 3 台泵，模拟液位控制和泵组轮换
- **灌装线**：8 头灌装机，模拟输送跟踪、流量控制、瓶子计数
- **贴标检测**：贴标机 + 视觉检测 + 剔除机构
- **码垛入库**：机器人码垛，模拟周期控制和托盘管理

### 🔌 多种通信方式
- **OPC UA**：标准工业通信协议，支持 TIA Portal / PLCSIM Advanced
- **Modbus TCP**：备用通信方式，兼容更多 PLC 品牌

### ⚠️ 故障注入系统
- 支持 11 种故障类型：卡死、漂移、噪声、偏移、短路、断路、间歇、延迟、泄漏、堵塞
- 预定义故障模板，一键注入
- 支持随机故障，模拟真实工况
- 可调节故障严重度和持续时间

### 📊 Web 可视化仪表盘
- 实时显示所有工站状态
- 动态进度条和数值显示
- 故障管理界面
- 通信状态监控
- 实时日志

## 快速开始

### 1. 安装依赖

```bash
cd C:\Temp\plc_simulation
pip install -r requirements.txt
```

### 2. 启动仿真系统

```bash
# 启动所有服务
python main.py

# 仅启动仿真和 Web（不启动 OPC UA 和 Modbus）
python main.py --no-opcua --no-modbus

# 指定 Web 端口
python main.py --web-port 8080

# 启动后自动开始仿真
python main.py --auto-start
```

### 3. 访问仪表盘

打开浏览器访问：http://localhost:8080

## 与 PLC 连接

### 方式一：OPC UA（推荐）

1. 启动仿真系统后，OPC UA 服务器监听 `opc.tcp://0.0.0.0:4840`
2. 在 TIA Portal 中配置 OPC UA 连接：
   - 连接类型：OPC UA
   - 服务器地址：`opc.tcp://localhost:4840`
   - 命名空间：`http://plc.simulation.server`
3. 映射变量到 PLC 地址

### 方式二：Modbus TCP

1. Modbus TCP 服务器监听 `localhost:5020`
2. 在 PLC 中配置 Modbus TCP 客户端：
   - 服务器地址：`127.0.0.1`
   - 端口：`5020`
   - 单位 ID：`1`
3. 按照 I/O 映射表读写寄存器

### 方式三：PLCSIM Advanced

如果使用 S7-PLCSIM Advanced，可以：
1. 使用仿真系统的 OPC UA 接口
2. 通过 PLCSIM Advanced 的 OPC UA 接口桥接
3. 或使用 Snap7 库直接通信

## I/O 映射表

### 数字量输入 (DI)

| PLC 地址 | 变量名 | 说明 |
|---------|--------|------|
| I0.0 | silo_S01.level_low | 原料A仓低料位 |
| I0.1 | silo_S02.level_low | 原料B仓低料位 |
| ... | ... | ... |
| I10.0 | safety.estop_zone1 | 安全区1急停 |

### 数字量输出 (DO)

| PLC 地址 | 变量名 | 说明 |
|---------|--------|------|
| Q0.0 | conveyor_C01.start_cmd | A输送启动 |
| Q0.6 | gate_G01.open_cmd | 进料阀1开命令 |
| ... | ... | ... |

### 模拟量输入 (AI)

| PLC 地址 | 变量名 | 量程 | 说明 |
|---------|--------|------|------|
| IW64 | silo_S01.level_pct | 0-100% | 原料A仓料位 |
| IW76 | scale_W01.weight_kg | 0-50kg | 秤1重量 |
| IW88 | reactor_R01.temp_c | 0-200°C | 反应釜1温度 |
| ... | ... | ... | ... |

### 模拟量输出 (AO)

| PLC 地址 | 变量名 | 量程 | 说明 |
|---------|--------|------|------|
| QW64 | conveyor_C01.speed_setpoint | 0-100% | A输送速度设定 |
| QW76 | reactor_R01.temp_sp | 0-200°C | 反应釜1温度设定 |
| ... | ... | ... | ... |

完整映射表请查看 `config/io_mapping.json`

## 故障注入

### 通过 Web 界面

1. 在仪表盘右侧选择故障模板
2. 输入目标变量（如 `scale_W01.weight_kg`）
3. 调节严重度
4. 点击"注入"

### 通过 API

```bash
# 注入秤漂移故障
curl -X POST http://localhost:8080/api/faults \
  -H "Content-Type: application/json" \
  -d '{
    "type": "drift",
    "target": "scale_W01.weight_kg",
    "severity": 0.5,
    "duration": 300
  }'

# 清除所有故障
curl -X POST http://localhost:8080/api/faults/clear_all

# 启用随机故障
curl -X POST http://localhost:8080/api/faults/random \
  -H "Content-Type: application/json" \
  -d '{"enabled": true, "probability": 0.005}'
```

### 故障类型

| 类型 | 说明 | 参数 |
|------|------|------|
| stuck | 卡死 | stuck_value |
| drift | 漂移 | drift_rate |
| noise | 噪声 | noise_level |
| offset | 偏移 | offset |
| short | 短路 | short_value |
| open | 断路 | - |
| intermittent | 间歇 | interval, duty |
| delay | 延迟 | delay_time |
| leak | 泄漏 | leak_rate |
| blockage | 堵塞 | blockage_pct |

## API 接口

| 接口 | 方法 | 说明 |
|------|------|------|
| /api/status | GET | 获取系统状态 |
| /api/states | GET | 获取仿真状态 |
| /api/history | GET | 获取历史记录 |
| /api/control | POST | 控制仿真（start/stop/pause/resume/reset） |
| /api/commands | POST | 设置控制命令 |
| /api/faults | GET | 获取故障列表 |
| /api/faults | POST | 注入故障 |
| /api/faults/<id> | DELETE | 清除故障 |
| /api/faults/clear_all | POST | 清除所有故障 |
| /api/faults/random | POST | 启用/禁用随机故障 |
| /api/recipes | GET | 获取配方列表 |
| /api/snapshot | GET | 获取当前快照 |
| /api/export_csv | POST | 导出历史记录 |

## 项目结构

```
plc_simulation/
├── config/
│   ├── line_config.json      # 产线配置
│   └── io_mapping.json       # I/O 映射
├── sim_engine/
│   ├── __init__.py
│   ├── core.py               # 仿真引擎核心
│   ├── stations.py           # 工站模型
│   ├── physics.py            # 物理模型
│   └── faults.py             # 故障注入
├── opc_server/
│   ├── __init__.py
│   └── server.py             # OPC UA 服务器
├── modbus_server/
│   ├── __init__.py
│   └── server.py             # Modbus TCP 服务器
├── web_ui/
│   ├── __init__.py
│   ├── app.py                # Flask 应用
│   ├── templates/
│   │   └── index.html        # 仪表盘页面
│   └── static/
│       ├── style.css         # 样式
│       └── dashboard.js      # 交互逻辑
├── main.py                   # 主入口
├── requirements.txt          # 依赖
└── README.md                 # 说明文档
```

## 测试场景示例

### 场景 1：称重精度测试

1. 启动仿真，观察秤的读数稳定过程
2. 注入 `scale_drift` 故障，观察 PLC 是否能检测到异常
3. 验证 PLC 的落差补偿算法是否有效

### 场景 2：温度控制测试

1. 设置反应釜温度设定值 80°C
2. 观察温度上升曲线和 PID 调节过程
3. 注入 `temp_noise` 故障，测试控制系统的鲁棒性
4. 注入 `sensor_open` 故障，验证安全联锁

### 场景 3：灌装线协调测试

1. 启动灌装线，观察瓶子输送和灌装过程
2. 调整输送速度，验证灌装精度
3. 注入 `intermittent_signal` 故障，测试检测系统
4. 验证剔除机构是否正确动作

### 场景 4：安全系统测试

1. 触发急停，验证所有设备安全停止
2. 打开安全门，验证相关设备联锁
3. 复位急停，验证设备能否正常恢复

## 开发计划

- [ ] 添加更多物理模型（粘度、密度、化学反应）
- [ ] 支持多产线并行仿真
- [ ] 添加历史趋势图表
- [ ] 支持配方下载和上传
- [ ] 添加性能统计（OEE、能耗）
- [ ] 支持 3D 可视化

## 许可证

MIT License

## 测试报告

### 测试完成时间
2026-06-09

### 测试结果汇总

| 阶段 | 测试项 | 状态 |
|------|--------|------|
| 1.1 | 仿真引擎核心测试 | ✅ 通过 |
| 1.2 | Modbus TCP 服务器测试 | ✅ 通过 |
| 1.3 | OPC UA 服务器测试 | ✅ 通过 |
| 1.4 | Web UI 测试 | ✅ 通过 |
| 2.1 | Bug 排查与修复 | ✅ 完成 |
| 3 | 端到端集成测试 | ✅ 通过 |

### 发现并修复的问题

1. **TankModel 噪声越界**
   - 问题：成品罐液位出现负值（-0%）
   - 原因：噪声叠加后未限制范围
   - 修复：在 `physics.py` 中对噪声后的值再次限制在 [0, capacity] 范围内

2. **Modbus TCP 数据不同步**
   - 问题：Modbus 寄存器读取值全为 0
   - 原因：
     - `setValues()` 调用参数错误（缺少地址参数）
     - 地址映射使用了错误的键名（var_name 而非 sim_var）
   - 修复：
     - 修正 `setValues(0, self.ai_data)` 调用
     - 使用 `sim_var` 作为映射键

3. **OPC UA 数据不更新**
   - 问题：OPC UA 节点值始终为 0
   - 原因：在 async 上下文中同步调用 `write_value()` 阻塞事件循环
   - 修复：将 `_update_opcua_data()` 改为 async 方法，使用 `await node.write_value()`

4. **pymodbus 3.8.x 兼容性**
   - 问题：`ModbusSlaveContext` 初始化参数错误
   - 原因：pymodbus 3.x API 变化
   - 修复：使用 `StartAsyncTcpServer` 替代 `StartTcpServer`

### 验证数据

**Modbus TCP 读取结果**：
```
AI 寄存器 [32-37]: [13823, 16589, 18432, 16588, 20735, 0]
  料仓S01料位: 50.0%
  料仓S02料位: 60.0%
  料仓S03料位: 66.7%
  料仓S04料位: 60.0%
  料仓S05料位: 75.0%
```

**OPC UA 读取结果**：
```
AI_silo_level_S01: 16588 (60.0%)
AI_silo_level_S02: 13824 (50.0%)
AI_silo_level_S03: 16588 (60.0%)
AI_silo_level_S04: 18431 (66.7%)
AI_silo_level_S05: 16589 (60.0%)
AI_silo_level_S06: 20735 (75.0%)
```

## 联系方式

如有问题或建议，欢迎反馈。
