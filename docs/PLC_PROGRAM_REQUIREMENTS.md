# PLC 程序要求规划

## 多产品批次配料与包装产线控制系统

**版本**: v1.0  
**日期**: 2026-06-09  
**仿真系统**: https://github.com/mianmianlingqi/plc-production-line-simulator

---

## 1. 系统概述

### 1.1 产线工艺流程

```
原料仓(S01-S06) → 称重配料(W01-W06) → 混合反应(R01-R03) → 成品暂存(T01-T03)
     ↓                   ↓                    ↓                    ↓
  输送机(C01-C06)    进料阀(G01-G06)     加热/冷却/搅拌         泵组(P01-P03)
                                                                      ↓
                    灌装线 → 贴标检测 → 码垛入库 → 成品出库
```

### 1.2 控制目标

| 目标 | 指标 |
|------|------|
| 配料精度 | ±0.5% FS |
| 温度控制精度 | ±1°C |
| 压力控制精度 | ±0.1 bar |
| 灌装精度 | ±0.5% |
| 产线节拍 | ≥60 瓶/分钟 |
| 系统可用率 | ≥95% |

---

## 2. 通信配置

### 2.1 Modbus TCP 通信（推荐）

| 参数 | 值 |
|------|-----|
| 服务器地址 | 127.0.0.1 |
| 端口 | 5020 |
| Unit ID | 1 |
| 周期 | 10ms |

### 2.2 OPC UA 通信（备选）

| 参数 | 值 |
|------|-----|
| 服务器地址 | opc.tcp://127.0.0.1:4840 |
| 安全策略 | None |
| 命名空间 | http://plc.simulation.server |
| 根节点 | SimData |

### 2.3 通信数据格式

仿真器对外输出 **PLC 原始值 (0-27648)**，对应 4-20mA 信号：

```
实际值 = 下限 + (原始值 / 27648) × (上限 - 下限)

示例：反应釜温度
  原始值 = 13824
  量程 = 0-200°C
  实际温度 = 0 + (13824 / 27648) × 200 = 100.0°C
```

---

## 3. I/O 地址映射表

### 3.1 数字量输入 (DI)

| 地址 | 变量名 | 说明 | 所属工站 |
|------|--------|------|----------|
| I0.0 | DI_silo_low_level_S01 | 原料A仓低料位 | 原料仓储 |
| I0.1 | DI_silo_low_level_S02 | 原料B仓低料位 | 原料仓储 |
| I0.2 | DI_silo_low_level_S03 | 原料C仓低料位 | 原料仓储 |
| I0.3 | DI_silo_low_level_S04 | 原料D仓低料位 | 原料仓储 |
| I0.4 | DI_silo_low_level_S05 | 原料E仓低料位 | 原料仓储 |
| I0.5 | DI_silo_low_level_S06 | 原料F仓低料位 | 原料仓储 |
| I0.6 | DI_silo_high_level_S01 | 原料A仓高料位 | 原料仓储 |
| I0.7 | DI_silo_high_level_S02 | 原料B仓高料位 | 原料仓储 |
| I1.0 | DI_silo_high_level_S03 | 原料C仓高料位 | 原料仓储 |
| I1.1 | DI_silo_high_level_S04 | 原料D仓高料位 | 原料仓储 |
| I1.2 | DI_silo_high_level_S05 | 原料E仓高料位 | 原料仓储 |
| I1.3 | DI_silo_high_level_S06 | 原料F仓高料位 | 原料仓储 |
| I1.4 | DI_conveyor_running_C01 | A输送运行反馈 | 原料仓储 |
| I1.5 | DI_conveyor_running_C02 | B输送运行反馈 | 原料仓储 |
| I1.6 | DI_conveyor_running_C03 | C输送运行反馈 | 原料仓储 |
| I1.7 | DI_conveyor_running_C04 | D输送运行反馈 | 原料仓储 |
| I2.0 | DI_conveyor_running_C05 | E输送运行反馈 | 原料仓储 |
| I2.1 | DI_conveyor_running_C06 | F输送运行反馈 | 原料仓储 |
| I2.2 | DI_scale_stable_W01 | 秤1稳定 | 称重配料 |
| I2.3 | DI_scale_stable_W02 | 秤2稳定 | 称重配料 |
| I2.4 | DI_scale_stable_W03 | 秤3稳定 | 称重配料 |
| I2.5 | DI_scale_stable_W04 | 秤4稳定 | 称重配料 |
| I2.6 | DI_scale_stable_W05 | 秤5稳定 | 称重配料 |
| I2.7 | DI_scale_stable_W06 | 秤6稳定 | 称重配料 |
| I3.0 | DI_gate_open_G01 | 进料阀1开反馈 | 称重配料 |
| I3.1 | DI_gate_open_G02 | 进料阀2开反馈 | 称重配料 |
| I3.2 | DI_gate_open_G03 | 进料阀3开反馈 | 称重配料 |
| I3.3 | DI_gate_open_G04 | 进料阀4开反馈 | 称重配料 |
| I3.4 | DI_gate_open_G05 | 进料阀5开反馈 | 称重配料 |
| I3.5 | DI_gate_open_G06 | 进料阀6开反馈 | 称重配料 |
| I3.6 | DI_gate_closed_G01 | 进料阀1关反馈 | 称重配料 |
| I3.7 | DI_gate_closed_G02 | 进料阀2关反馈 | 称重配料 |
| I4.0 | DI_gate_closed_G03 | 进料阀3关反馈 | 称重配料 |
| I4.1 | DI_gate_closed_G04 | 进料阀4关反馈 | 称重配料 |
| I4.2 | DI_gate_closed_G05 | 进料阀5关反馈 | 称重配料 |
| I4.3 | DI_gate_closed_G06 | 进料阀6关反馈 | 称重配料 |
| I4.4 | DI_reactor_temp_high_R01 | 反应釜1温度高报警 | 混合反应 |
| I4.5 | DI_reactor_temp_high_R02 | 反应釜2温度高报警 | 混合反应 |
| I4.6 | DI_reactor_temp_high_R03 | 反应釜3温度高报警 | 混合反应 |
| I4.7 | DI_reactor_pressure_high_R01 | 反应釜1压力高报警 | 混合反应 |
| I5.0 | DI_reactor_pressure_high_R02 | 反应釜2压力高报警 | 混合反应 |
| I5.1 | DI_reactor_pressure_high_R03 | 反应釜3压力高报警 | 混合反应 |
| I5.2 | DI_reactor_agitator_running_R01 | 反应釜1搅拌运行 | 混合反应 |
| I5.3 | DI_reactor_agitator_running_R02 | 反应釜2搅拌运行 | 混合反应 |
| I5.4 | DI_reactor_agitator_running_R03 | 反应釜3搅拌运行 | 混合反应 |
| I5.5 | DI_tank_level_high_T01 | 成品罐1高液位 | 成品暂存 |
| I5.6 | DI_tank_level_high_T02 | 成品罐2高液位 | 成品暂存 |
| I5.7 | DI_tank_level_high_T03 | 成品罐3高液位 | 成品暂存 |
| I6.0 | DI_tank_level_low_T01 | 成品罐1低液位 | 成品暂存 |
| I6.1 | DI_tank_level_low_T02 | 成品罐2低液位 | 成品暂存 |
| I6.2 | DI_tank_level_low_T03 | 成品罐3低液位 | 成品暂存 |
| I6.3 | DI_pump_running_P01 | 泵1运行反馈 | 成品暂存 |
| I6.4 | DI_pump_running_P02 | 泵2运行反馈 | 成品暂存 |
| I6.5 | DI_pump_running_P03 | 泵3运行反馈 | 成品暂存 |
| I6.6 | DI_filling_conveyor_running | 灌装输送运行 | 灌装线 |
| I6.7 | DI_bottle_present_fill | 灌装位有瓶 | 灌装线 |
| I7.0 | DI_bottle_present_label | 贴标位有瓶 | 贴标检测 |
| I7.1 | DI_label_applied | 标签已贴 | 贴标检测 |
| I7.2 | DI_inspection_pass | 检测合格 | 贴标检测 |
| I7.3 | DI_box_present_pallet | 码垛位有箱 | 码垛入库 |
| I7.4 | DI_robot_ready | 机器人就绪 | 码垛入库 |
| I7.5 | DI_robot_busy | 机器人忙碌 | 码垛入库 |
| I7.6 | DI_robot_fault | 机器人故障 | 码垛入库 |
| I7.7 | DI_pallet_full | 托盘满 | 码垛入库 |
| I10.0 | DI_estop_zone1 | 安全区1急停 | 安全系统 |
| I10.1 | DI_estop_zone2 | 安全区2急停 | 安全系统 |
| I10.2 | DI_estop_zone3 | 安全区3急停 | 安全系统 |
| I10.3 | DI_safety_door1_closed | 安全门1关闭 | 安全系统 |
| I10.4 | DI_safety_door2_closed | 安全门2关闭 | 安全系统 |
| I10.5 | DI_safety_door3_closed | 安全门3关闭 | 安全系统 |

### 3.2 数字量输出 (DO)

| 地址 | 变量名 | 说明 | 所属工站 |
|------|--------|------|----------|
| Q0.0 | DO_conveyor_start_C01 | A输送启动 | 原料仓储 |
| Q0.1 | DO_conveyor_start_C02 | B输送启动 | 原料仓储 |
| Q0.2 | DO_conveyor_start_C03 | C输送启动 | 原料仓储 |
| Q0.3 | DO_conveyor_start_C04 | D输送启动 | 原料仓储 |
| Q0.4 | DO_conveyor_start_C05 | E输送启动 | 原料仓储 |
| Q0.5 | DO_conveyor_start_C06 | F输送启动 | 原料仓储 |
| Q0.6 | DO_gate_open_G01 | 进料阀1开命令 | 称重配料 |
| Q0.7 | DO_gate_open_G02 | 进料阀2开命令 | 称重配料 |
| Q1.0 | DO_gate_open_G03 | 进料阀3开命令 | 称重配料 |
| Q1.1 | DO_gate_open_G04 | 进料阀4开命令 | 称重配料 |
| Q1.2 | DO_gate_open_G05 | 进料阀5开命令 | 称重配料 |
| Q1.3 | DO_gate_open_G06 | 进料阀6开命令 | 称重配料 |
| Q1.4 | DO_gate_close_G01 | 进料阀1关命令 | 称重配料 |
| Q1.5 | DO_gate_close_G02 | 进料阀2关命令 | 称重配料 |
| Q1.6 | DO_gate_close_G03 | 进料阀3关命令 | 称重配料 |
| Q1.7 | DO_gate_close_G04 | 进料阀4关命令 | 称重配料 |
| Q2.0 | DO_gate_close_G05 | 进料阀5关命令 | 称重配料 |
| Q2.1 | DO_gate_close_G06 | 进料阀6关命令 | 称重配料 |
| Q2.2 | DO_reactor_heater_on_R01 | 反应釜1加热 | 混合反应 |
| Q2.3 | DO_reactor_heater_on_R02 | 反应釜2加热 | 混合反应 |
| Q2.4 | DO_reactor_heater_on_R03 | 反应釜3加热 | 混合反应 |
| Q2.5 | DO_reactor_cooler_on_R01 | 反应釜1冷却 | 混合反应 |
| Q2.6 | DO_reactor_cooler_on_R02 | 反应釜2冷却 | 混合反应 |
| Q2.7 | DO_reactor_cooler_on_R03 | 反应釜3冷却 | 混合反应 |
| Q3.0 | DO_reactor_agitator_start_R01 | 反应釜1搅拌启动 | 混合反应 |
| Q3.1 | DO_reactor_agitator_start_R02 | 反应釜2搅拌启动 | 混合反应 |
| Q3.2 | DO_reactor_agitator_start_R03 | 反应釜3搅拌启动 | 混合反应 |
| Q3.3 | DO_pump_start_P01 | 泵1启动 | 成品暂存 |
| Q3.4 | DO_pump_start_P02 | 泵2启动 | 成品暂存 |
| Q3.5 | DO_pump_start_P03 | 泵3启动 | 成品暂存 |
| Q3.6 | DO_filling_conveyor_start | 灌装输送启动 | 灌装线 |
| Q3.7 | DO_filling_head_open | 灌装头开 | 灌装线 |
| Q4.0 | DO_labeler_start | 贴标机启动 | 贴标检测 |
| Q4.1 | DO_reject_activate | 剔除动作 | 贴标检测 |
| Q4.2 | DO_robot_start_cycle | 机器人启动 | 码垛入库 |
| Q4.3 | DO_pallet_conveyor_start | 码垛输送启动 | 码垛入库 |

### 3.3 模拟量输入 (AI) - 0-27648 对应 4-20mA

| 地址 | 变量名 | 量程 | 说明 |
|------|--------|------|------|
| IW64 | AI_silo_level_S01 | 0-100% | 原料A仓料位 |
| IW66 | AI_silo_level_S02 | 0-100% | 原料B仓料位 |
| IW68 | AI_silo_level_S03 | 0-100% | 原料C仓料位 |
| IW70 | AI_silo_level_S04 | 0-100% | 原料D仓料位 |
| IW72 | AI_silo_level_S05 | 0-100% | 原料E仓料位 |
| IW74 | AI_silo_level_S06 | 0-100% | 原料F仓料位 |
| IW76 | AI_scale_weight_W01 | 0-50kg | 秤1重量 |
| IW78 | AI_scale_weight_W02 | 0-50kg | 秤2重量 |
| IW80 | AI_scale_weight_W03 | 0-30kg | 秤3重量 |
| IW82 | AI_scale_weight_W04 | 0-30kg | 秤4重量 |
| IW84 | AI_scale_weight_W05 | 0-10kg | 秤5重量 |
| IW86 | AI_scale_weight_W06 | 0-10kg | 秤6重量 |
| IW88 | AI_reactor_temp_R01 | 0-200°C | 反应釜1温度 |
| IW90 | AI_reactor_temp_R02 | 0-200°C | 反应釜2温度 |
| IW92 | AI_reactor_temp_R03 | 0-200°C | 反应釜3温度 |
| IW94 | AI_reactor_pressure_R01 | 0-6bar | 反应釜1压力 |
| IW96 | AI_reactor_pressure_R02 | 0-6bar | 反应釜2压力 |
| IW98 | AI_reactor_pressure_R03 | 0-6bar | 反应釜3压力 |
| IW100 | AI_reactor_level_R01 | 0-100% | 反应釜1液位 |
| IW102 | AI_reactor_level_R02 | 0-100% | 反应釜2液位 |
| IW104 | AI_reactor_level_R03 | 0-100% | 反应釜3液位 |
| IW106 | AI_tank_level_T01 | 0-100% | 成品罐1液位 |
| IW108 | AI_tank_level_T02 | 0-100% | 成品罐2液位 |
| IW110 | AI_tank_level_T03 | 0-100% | 成品罐3液位 |
| IW112 | AI_flow_meter_FM01 | 0-100L/min | 灌装流量 |
| IW114 | AI_filling_weight | 0-5000g | 灌装当前重量 |
| IW116 | AI_conveyor_encoder | 脉冲 | 输送编码器 |
| IW118 | AI_bottle_count | 个 | 瓶子计数 |
| IW120 | AI_pallet_box_count | 个 | 码垛箱数 |

### 3.4 模拟量输出 (AO) - 0-27648 对应 4-20mA

| 地址 | 变量名 | 量程 | 说明 |
|------|--------|------|------|
| QW64 | AO_conveyor_speed_C01 | 0-100% | A输送速度设定 |
| QW66 | AO_conveyor_speed_C02 | 0-100% | B输送速度设定 |
| QW68 | AO_conveyor_speed_C03 | 0-100% | C输送速度设定 |
| QW70 | AO_conveyor_speed_C04 | 0-100% | D输送速度设定 |
| QW72 | AO_conveyor_speed_C05 | 0-100% | E输送速度设定 |
| QW74 | AO_conveyor_speed_C06 | 0-100% | F输送速度设定 |
| QW76 | AO_reactor_temp_sp_R01 | 0-200°C | 反应釜1温度设定 |
| QW78 | AO_reactor_temp_sp_R02 | 0-200°C | 反应釜2温度设定 |
| QW80 | AO_reactor_temp_sp_R03 | 0-200°C | 反应釜3温度设定 |
| QW82 | AO_reactor_pressure_sp_R01 | 0-6bar | 反应釜1压力设定 |
| QW84 | AO_reactor_pressure_sp_R02 | 0-6bar | 反应釜2压力设定 |
| QW86 | AO_reactor_pressure_sp_R03 | 0-6bar | 反应釜3压力设定 |
| QW88 | AO_reactor_agitator_sp_R01 | 0-300rpm | 反应釜1搅拌速度 |
| QW90 | AO_reactor_agitator_sp_R02 | 0-300rpm | 反应釜2搅拌速度 |
| QW92 | AO_reactor_agitator_sp_R03 | 0-250rpm | 反应釜3搅拌速度 |
| QW94 | AO_pump_speed_P01 | 0-100% | 泵1速度 |
| QW96 | AO_pump_speed_P02 | 0-100% | 泵2速度 |
| QW98 | AO_pump_speed_P03 | 0-100% | 泵3速度 |
| QW100 | AO_filling_conveyor_speed | 0-100% | 灌装输送速度 |
| QW102 | AO_filling_target_weight | 0-5000g | 灌装目标重量 |

---

## 4. 数据块规划

### 4.1 DB100 - Modbus 通信数据区

```
DB100 "Modbus_Comm"
// 数字量输入 (从仿真器读取)
  DI_Silo_Low_S01    : Bool;   // I0.0 映射
  DI_Silo_Low_S02    : Bool;
  // ... 共 62 个 DI
  DI_Estop_Zone1     : Bool;   // I10.0 映射
  // ... 共 6 个安全 DI

// 数字量输出 (写入仿真器)
  DO_Conveyor_C01    : Bool;   // Q0.0 映射
  DO_Conveyor_C02    : Bool;
  // ... 共 30 个 DO

// 模拟量输入 (从仿真器读取, INT 类型 0-27648)
  AI_Silo_Level_S01  : Int;    // IW64 映射
  AI_Silo_Level_S02  : Int;
  // ... 共 29 个 AI

// 模拟量输出 (写入仿真器, INT 类型 0-27648)
  AO_Conveyor_C01    : Int;    // QW64 映射
  AO_Conveyor_C02    : Int;
  // ... 共 20 个 AO
```

### 4.2 DB101 - 标度变换后实际值

```
DB101 "Scaled_Values"
// 料仓料位 (REAL, 0-100%)
  Silo_Level_S01     : Real;
  Silo_Level_S02     : Real;
  // ... S01-S06

// 称重重量 (REAL, kg)
  Scale_Weight_W01   : Real;
  Scale_Weight_W02   : Real;
  // ... W01-W06

// 反应釜参数 (REAL)
  Reactor_Temp_R01   : Real;   // °C
  Reactor_Press_R01  : Real;   // bar
  Reactor_Level_R01  : Real;   // %
  // ... R01-R03

// 成品罐液位 (REAL, 0-100%)
  Tank_Level_T01     : Real;
  // ... T01-T03

// 灌装参数 (REAL)
  Filling_Flow       : Real;   // L/min
  Filling_Weight     : Real;   // g
  Bottle_Count       : Int;    // 个
```

### 4.3 DB102 - 配方数据

```
DB102 "Recipe_Data"
// 当前配方号
  Recipe_ID          : Int;
  Recipe_Name        : String[32];

// 配料目标 (REAL, kg)
  Target_W01         : Real;   // 原料A
  Target_W02         : Real;   // 原料B
  Target_W03         : Real;
  Target_W04         : Real;
  Target_W05         : Real;
  Target_W06         : Real;

// 反应参数 (REAL)
  React_Temp_SP      : Real;   // 温度设定 °C
  React_Press_SP     : Real;   // 压力设定 bar
  React_Agitator_SP  : Real;   // 搅拌速度 rpm
  React_Duration     : Real;   // 反应时间 min

// 灌装参数 (REAL)
  Fill_Target_Weight : Real;   // 目标重量 g
  Fill_Tolerance     : Real;   // 允许误差 g
```

### 4.4 DB103 - 报警数据

```
DB103 "Alarm_Data"
// 报警标志
  Alarm_Silo_Low     : Array[1..6] of Bool;
  Alarm_Silo_High    : Array[1..6] of Bool;
  Alarm_Reactor_Temp : Array[1..3] of Bool;
  Alarm_Reactor_Press: Array[1..3] of Bool;
  Alarm_Tank_Low     : Array[1..3] of Bool;
  Alarm_Tank_High    : Array[1..3] of Bool;
  Alarm_Robot_Fault  : Bool;

// 报警记录
  Alarm_Count        : Int;
  Alarm_Log          : Array[1..100] of Struct
    TimeStamp        : DTL;
    Alarm_ID         : Int;
    Alarm_Text       : String[64];
  End_Struct;
```

### 4.5 DB104 - 生产统计

```
DB104 "Production_Data"
// 批次信息
  Batch_ID           : Int;
  Batch_Start        : DTL;
  Batch_End          : DTL;
  Batch_Status       : Int;    // 0=空闲, 1=配料, 2=反应, 3=灌装, 4=完成

// 产量统计
  Total_Bottles      : DInt;
  Good_Bottles       : DInt;
  Reject_Bottles     : DInt;
  Total_Pallets      : DInt;

// OEE 数据
  Run_Time           : Real;   // 运行时间 min
  Idle_Time          : Real;   // 空闲时间 min
  Fault_Time         : Real;   // 故障时间 min
  OEE                : Real;   // 设备综合效率 %
```

---

## 5. 程序块结构

### 5.1 组织块 (OB)

| 块号 | 名称 | 说明 | 周期 |
|------|------|------|------|
| OB1 | Main | 主循环 | 循环 |
| OB10 | Modbus_Comm | Modbus 通信处理 | 100ms |
| OB30 | Fast_Control | 快速控制（PID） | 10ms |
| OB82 | Diag_Error | 诊断中断 | 事件 |

### 5.2 功能块 (FB)

| 块号 | 名称 | 说明 | 调用位置 |
|------|------|------|----------|
| FB100 | FB_Silo_Control | 料仓控制 | OB1 |
| FB110 | FB_Conveyor_Control | 输送机控制 | OB1 |
| FB120 | FB_Weighing_Control | 称重配料控制 | OB1 |
| FB130 | FB_Reactor_Control | 反应釜控制 | OB1/OB30 |
| FB140 | FB_Tank_Control | 成品罐控制 | OB1 |
| FB150 | FB_Filling_Control | 灌装线控制 | OB1 |
| FB160 | FB_Labeling_Control | 贴标检测控制 | OB1 |
| FB170 | FB_Palletizing_Control | 码垛入库控制 | OB1 |
| FB200 | FB_Recipe_Manager | 配方管理 | OB1 |
| FB210 | FB_Alarm_Manager | 报警管理 | OB1 |
| FB220 | FB_Production_Stats | 生产统计 | OB1 |
| FB500 | FB_PID_Controller | PID 控制器 | FB130 |
| FB510 | FB_Motor_Control | 电机控制（带互锁） | FB110/FB150 |
| FB520 | FB_Valve_Control | 阀门控制（双速） | FB120 |
| FB530 | FB_Scale_Processing | 称重信号处理 | FB120 |
| FB600 | FB_Modbus_Client | Modbus TCP 客户端 | OB10 |

### 5.3 功能 (FC)

| 块号 | 名称 | 说明 |
|------|------|------|
| FC100 | FC_Scale_Convert | 标度变换 (NORM_X + SCALE_X) |
| FC101 | FC_Unit_Convert | 单位转换 |
| FC110 | FC_Alarm_Check | 报警检查 |
| FC120 | FC_Timer_Control | 定时器管理 |
| FC200 | FC_Recipe_Load | 配方加载 |
| FC201 | FC_Recipe_Save | 配方保存 |

---

## 6. 控制逻辑要求

### 6.1 原料仓储控制 (FB100)

**功能要求**：
- 监测 6 个料仓料位（高/低报警）
- 控制 6 条输送机启停
- 输送机启动前检查料仓料位（低料位禁止启动）

**控制逻辑**：
```
IF 料仓料位 > 10% AND 无故障 THEN
    允许启动输送机
ELSE
    禁止启动输送机，报警
END_IF
```

### 6.2 称重配料控制 (FB120)

**功能要求**：
- 按配方目标重量进行配料
- 双速进料（快速→慢速→滴加）
- 落差补偿算法
- 称重稳定判断

**控制逻辑**：
```
// 双速进料控制
IF 当前重量 < (目标 - 落差补偿) * 0.8 THEN
    快速进料
ELSIF 当前重量 < (目标 - 落差补偿) THEN
    慢速进料
ELSE
    关闭阀门
END_IF

// 落差补偿
落差补偿 = 上次实际 - 上次目标 + 基础补偿值

// 完成判断
IF 秤稳定 AND ABS(实际 - 目标) < 允许误差 THEN
    配料完成
END_IF
```

### 6.3 反应釜控制 (FB130)

**功能要求**：
- 温度 PID 控制（加热/冷却切换）
- 压力 PID 控制
- 搅拌速度控制
- 多阶段反应控制
- 安全联锁（温度高/压力高报警）

**控制逻辑**：
```
// 温度控制（分程控制）
IF 温度 < 设定值 - 死区 THEN
    启动加热，关闭冷却
ELSIF 温度 > 设定值 + 死区 THEN
    启动冷却，关闭加热
ELSE
    保持当前状态
END_IF

// 安全联锁
IF 温度 > 180°C OR 压力 > 5.0 bar THEN
    紧急冷却
    关闭进料
    报警
END_IF
```

### 6.4 灌装线控制 (FB150)

**功能要求**：
- 瓶子检测与计数
- 定量灌装控制
- 输送速度同步
- 不合格品剔除

**控制逻辑**：
```
// 灌装控制
IF 有瓶检测 AND 输送运行 THEN
    打开灌装头
    监测灌装重量
    IF 重量 >= 目标重量 THEN
        关闭灌装头
        计数 +1
    END_IF
END_IF

// 剔除控制
IF 检测不合格 THEN
    启动剔除机构
    不合格计数 +1
END_IF
```

### 6.5 码垛入库控制 (FB170)

**功能要求**：
- 机器人码垛控制
- 托盘管理（层数、箱数）
- 满托盘更换

**控制逻辑**：
```
// 码垛控制
IF 有箱检测 AND 机器人就绪 THEN
    启动机器人码垛
    箱计数 +1
    IF 当前层箱数 >= 12 THEN
        层计数 +1
        当前层箱数 = 0
    END_IF
    IF 层计数 >= 5 THEN
        托盘满标志 = TRUE
    END_IF
END_IF
```

---

## 7. PID 参数建议

### 7.1 反应釜温度 PID

| 参数 | 值 | 说明 |
|------|-----|------|
| Kp | 2.0 | 比例增益 |
| Ki | 0.1 | 积分时间 |
| Kd | 0.5 | 微分时间 |
| 输出范围 | 0-100% | 加热/冷却功率 |
| 采样周期 | 10ms | OB30 周期 |

### 7.2 反应釜压力 PID

| 参数 | 值 | 说明 |
|------|-----|------|
| Kp | 1.5 | 比例增益 |
| Ki | 0.05 | 积分时间 |
| Kd | 0.3 | 微分时间 |
| 输出范围 | 0-100% | 阀门开度 |
| 采样周期 | 10ms | OB30 周期 |

---

## 8. 安全逻辑要求

### 8.1 急停处理

```
// 急停触发时
IF 急停信号 THEN
    停止所有输送机
    关闭所有阀门
    停止加热
    启动冷却
    停止搅拌
    记录报警
END_IF
```

### 8.2 安全门监控

```
// 安全门打开时
IF 安全门打开 THEN
    停止相关区域设备
    禁止启动
    记录报警
END_IF

// 安全门关闭后
IF 安全门关闭 AND 复位确认 THEN
    允许手动复位
    清除报警
END_IF
```

### 8.3 互锁逻辑

| 条件 | 动作 |
|------|------|
| 料仓低料位 | 禁止启动对应输送机 |
| 反应釜温度高 | 紧急冷却，禁止加热 |
| 反应釜压力高 | 泄压阀打开，禁止进料 |
| 机器人故障 | 禁止启动码垛 |
| 灌装位无瓶 | 禁止打开灌装头 |

---

## 9. HMI 画面规划

### 9.1 主画面

- 产线总览流程图
- 各工站状态指示
- 产量统计显示
- 报警滚动条

### 9.2 原料仓储画面

- 6 个料仓料位柱状图
- 输送机状态指示
- 输送机手动控制按钮

### 9.3 称重配料画面

- 6 台秤实时重量
- 配料进度条
- 配方选择
- 配料历史记录

### 9.4 反应釜画面

- 温度/压力/液位实时曲线
- PID 参数设置
- 反应阶段指示
- 报警指示

### 9.5 灌装线画面

- 灌装头状态
- 瓶子计数
- 灌装重量趋势
- 合格率统计

### 9.6 报警画面

- 实时报警列表
- 历史报警查询
- 报警确认按钮

### 9.7 配方管理画面

- 配方列表
- 配方编辑
- 配方下载/上传

---

## 10. 测试用例

### 10.1 基础功能测试

| 编号 | 测试项 | 预期结果 |
|------|--------|----------|
| T01 | 输送机启动/停止 | DO 输出正确，DI 反馈正常 |
| T02 | 阀门开/关 | DO 输出正确，DI 反馈正常 |
| T03 | 模拟量读取 | AI 标度变换后值正确 |
| T04 | 模拟量输出 | AO 写入后仿真器响应 |

### 10.2 配料功能测试

| 编号 | 测试项 | 预期结果 |
|------|--------|----------|
| T10 | 单秤配料 | 达到目标重量后自动停止 |
| T11 | 多秤连续配料 | 按顺序完成所有秤配料 |
| T12 | 落差补偿 | 实际重量误差 < 0.5% |
| T13 | 配料超时 | 超时报警，停止配料 |

### 10.3 反应控制测试

| 编号 | 测试项 | 预期结果 |
|------|--------|----------|
| T20 | 温度 PID 控制 | 温度稳定在设定值 ±1°C |
| T21 | 压力 PID 控制 | 压力稳定在设定值 ±0.1bar |
| T22 | 温度高报警 | 触发报警，紧急冷却 |
| T23 | 多阶段反应 | 按阶段自动切换 |

### 10.4 灌装线测试

| 编号 | 测试项 | 预期结果 |
|------|--------|----------|
| T30 | 瓶子检测 | 正确检测瓶子到达 |
| T31 | 定量灌装 | 灌装重量误差 < 0.5% |
| T32 | 不合格剔除 | 正确剔除不合格品 |
| T33 | 产量统计 | 计数准确 |

### 10.5 安全功能测试

| 编号 | 测试项 | 预期结果 |
|------|--------|----------|
| T40 | 急停触发 | 所有设备安全停止 |
| T41 | 安全门打开 | 相关设备停止 |
| T42 | 互锁逻辑 | 满足条件才能启动 |
| T43 | 故障恢复 | 复位后可正常启动 |

---

## 11. 开发计划

| 阶段 | 内容 | 周期 |
|------|------|------|
| 1 | 通信配置 + 基础 I/O | 1 周 |
| 2 | 原料仓储 + 称重配料 | 1 周 |
| 3 | 反应釜控制 + PID | 1 周 |
| 4 | 灌装线 + 贴标检测 | 1 周 |
| 5 | 码垛入库 + 安全逻辑 | 1 周 |
| 6 | 配方管理 + 报警 | 0.5 周 |
| 7 | HMI 画面 | 1 周 |
| 8 | 联调测试 | 1 周 |
| **总计** | | **7.5 周** |

---

## 12. 附录

### 12.1 标度变换公式

```
// 从 PLC 原始值 (0-27648) 转换为实际值
实际值 = NORM_X(MIN:=0, MAX:=27648, VALUE:=原始值)
实际值 = SCALE_X(MIN:=下限, MAX:=上限, VALUE:=NORM_X结果)

// 示例：料仓料位
// 原始值 = 16588
// 量程 = 0-100%
实际值 = 16588 / 27648 * 100 = 60.0%

// 示例：反应釜温度
// 原始值 = 13824
// 量程 = 0-200°C
实际值 = 13824 / 27648 * 200 = 100.0°C
```

### 12.2 通信周期建议

| 数据类型 | 周期 | 说明 |
|----------|------|------|
| 数字量 | 100ms | 状态变化不频繁 |
| 模拟量 | 100ms | 与 PID 采样周期匹配 |
| 配方数据 | 事件触发 | 配方切换时 |
| 报警数据 | 事件触发 | 报警发生时 |

### 12.3 相关文档

- 仿真系统 README: https://github.com/mianmianlingqi/plc-production-line-simulator
- Modbus TCP 协议规范
- OPC UA 协议规范
- TIA Portal V17 编程手册
