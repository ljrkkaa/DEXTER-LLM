# DEXTER-LLM 项目结构详解

## 目录

- [项目概述](#项目概述)
- [技术栈](#技术栈)
- [整体架构](#整体架构)
- [目录结构](#目录结构)
- [核心模块详解](#核心模块详解)
- [数据流说明](#数据流说明)
- [配置说明](#配置说明)
- [运行指南](#运行指南)

---

## 项目概述

**DEXTER-LLM**（Dynamic and Explainable Coordination of Multi-Robot Systems in Unknown Environments via Large Language Models）是一个用于异构多机器人系统在未知环境中进行动态长期任务规划的框架。该框架通过集成大语言模型（LLM）进行实时推理，结合基于模型的优化方法进行任务调度，实现自适应任务分解、最优分配和鲁棒执行。

### 核心特性

- 🛠️ **动态任务分解**：利用 LLM 根据环境观察实时生成可执行的子任务
- ⏰ **最优任务调度**：考虑异构能力和资源约束，将子任务最优地分配给机器人
- 🔁 **多速率自适应**：事件驱动地适应在线检测到的新特征和任务
- 📝 **可解释性与可验证性**：人在回路的验证和可解释的规划
- 🌐 **可扩展性与通用性**：支持大规模部署和复杂任务

---

## 技术栈

| 技术 | 版本 | 用途 |
|------|------|------|
| Ubuntu | 20.04 | 操作系统 |
| ROS | Noetic | 机器人操作系统框架 |
| Python | 3.8 | 主要编程语言 |
| Gurobi | 11.0.3 | MILP 优化求解器 |
| OpenAI API | - | LLM 接口 |
| CVXPY | - | 优化建模 |
| NumPy | - | 数值计算 |

---

## 整体架构

系统采用面向服务的架构，ROS 节点通过话题（Topics）和服务（Services）进行通信：

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              DEXTER-LLM 系统架构                             │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐                  │
│  │  task_gen    │    │  task_alloc  │    │    test      │                  │
│  │    _llm      │    │    _milp     │    │  (task_mgr)  │                  │
│  │              │    │              │    │              │                  │
│  │ LLM任务分解  │    │ MILP任务分配 │    │  主协调节点   │                  │
│  └──────┬───────┘    └──────┬───────┘    └──────┬───────┘                  │
│         │                  │                   │                           │
│         │ /gen_tasks       │ /task_alloc       │ 调用服务                   │
│         │ 服务             │ 服务              │                           │
│         ▼                  ▼                   ▼                           │
│  ┌──────────────────────────────────────────────────────────────┐         │
│  │                    ROS 通信中间层                             │         │
│  └──────────────────────────────────────────────────────────────┘         │
│                                   │                                       │
│         ┌─────────────────────────┼─────────────────────────┐            │
│         ▼                         ▼                         ▼            │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐  │            │
│  │simple_world  │    │  gantt_ros   │    │  ego_planner │  │            │
│  │   _sim       │    │              │    │   (UAV模拟)  │  │            │
│  │              │    │              │    │              │  │            │
│  │ 世界状态模拟 │    │ 甘特图可视化 │    │ 轨迹规划器   │  │            │
│  └──────────────┘    └──────────────┘    └──────────────┘  │            │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 目录结构

```
DEXTER-LLM/
├── README.md                          # 项目简介和快速入门
├── CLAUDE.md                          # 开发者指南
├── LICENSE                            # GPL v3 许可证
├── .gitignore                         # Git 忽略配置
├── .gitmodules                        # Git 子模块配置
│
├── docs/                              # 项目文档和网站
│   ├── index.html                     # 项目主页
│   └── static/                        # 静态资源
│       ├── css/                       # 样式文件
│       ├── images/                    # 图片资源
│       ├── js/                        # JavaScript 文件
│       └── videos/                    # 演示视频
│
├── src/                               # ROS 工作区源代码
│   ├── CMakeLists.txt                 # 顶层 CMake 配置
│   │
│   ├── task_gen_llm/                  # LLM 任务生成模块
│   │   ├── CMakeLists.txt
│   │   ├── package.xml
│   │   ├── README.md
│   │   ├── launch/                    # 启动文件
│   │   │   └── test.launch
│   │   ├── prompt_templates/          # 提示词模板
│   │   │   └── factory_rescue.json
│   │   ├── scripts/                   # Python 脚本
│   │   │   ├── task_gen_manager.py    # ROS 服务节点
│   │   │   └── task_gen_client.py     # OpenAI API 客户端
│   │   ├── srv/                       # 服务定义
│   │   │   └── TaskGenSrv.srv
│   │   └── test/                      # 测试
│   │       └── test_node.py
│   │
│   ├── task_alloc_milp/               # MILP 任务分配模块
│   │   ├── CMakeLists.txt
│   │   ├── package.xml
│   │   ├── README.md
│   │   ├── images/                    # 文档图片
│   │   │   └── Mathematical Model.jpg
│   │   ├── launch/
│   │   │   └── test.launch
│   │   ├── scripts/
│   │   │   ├── task_alloc_ros.py      # ROS 服务节点
│   │   │   ├── task_alloc_solver.py   # MILP 求解器
│   │   │   └── task_alloc_dataclasses.py  # 数据类定义
│   │   ├── srv/
│   │   │   └── TaskAllocSrv.srv
│   │   └── test/
│   │       └── test_node.py
│   │
│   ├── test/                          # 主测试/协调模块
│   │   ├── CMakeLists.txt
│   │   ├── package.xml
│   │   ├── config/
│   │   │   └── default.rviz           # RViz 配置
│   │   ├── files/                     # 场景配置文件
│   │   │   ├── Factory_llm_preset.json  # 工厂场景 LLM 预设
│   │   │   ├── Factory_llm.json
│   │   │   ├── Factory_script.txt     # 工厂场景脚本
│   │   │   ├── Factory_sim.json       # 工厂场景模拟配置
│   │   │   ├── Factory.dae            # 工厂 3D 模型
│   │   │   ├── Ice_llm_preset.json    # 北极场景 LLM 预设
│   │   │   ├── Ice_llm.json
│   │   │   ├── Ice_script.txt         # 北极场景脚本
│   │   │   ├── Ice_sim.json           # 北极场景模拟配置
│   │   │   ├── Ice.dae                # 北极 3D 模型
│   │   │   └── Albedo.png             # 纹理贴图
│   │   ├── launch/                    # 启动文件
│   │   │   ├── rviz.launch            # 启动 RViz
│   │   │   ├── map.launch             # 加载工厂地图
│   │   │   ├── map_ice.launch         # 加载北极地图
│   │   │   ├── sim.launch             # 启动工厂模拟
│   │   │   ├── sim_ice.launch         # 启动北极模拟
│   │   │   ├── test.launch            # 启动工厂测试
│   │   │   └── test_ice.launch        # 启动北极测试
│   │   └── scripts/
│   │       ├── task_manager.py        # 主协调节点
│   │       ├── task_database.py       # 内存数据库
│   │       ├── map.py                 # 地图处理
│   │       ├── marker_factory.py      # RViz 标记生成器
│   │       └── scripts_player.py      # 脚本播放器
│   │
│   ├── simple_world_sim/              # 世界模拟模块
│   │   ├── CMakeLists.txt
│   │   ├── package.xml
│   │   ├── README.md
│   │   ├── config/
│   │   │   └── Factory.json           # 工厂配置
│   │   ├── launch/
│   │   │   └── test.launch
│   │   ├── models/                    # 3D 模型
│   │   │   ├── Image_0.png
│   │   │   └── UGV.dae
│   │   ├── scripts/
│   │   │   ├── world_manager.py       # 世界状态管理
│   │   │   ├── world_classes.py       # 对象和机器人类
│   │   │   └── marker_factory.py      # 标记生成
│   │   └── test/
│   │       └── test_node.py
│   │
│   ├── gantt_ros/                     # 甘特图可视化模块
│   │   ├── CMakeLists.txt
│   │   ├── package.xml
│   │   └── scripts/
│   │       └── gantt.py               # 甘特图生成
│   │
│   └── ego_planner/                   # UAV 轨迹规划器（子模块）
│       ├── planner/                   # 规划器核心
│       │   ├── bspline_opt/           # B样条优化
│       │   ├── path_searching/        # 路径搜索（A*）
│       │   ├── plan_env/              # 环境规划
│       │   ├── plan_manage/           # 规划管理
│       │   └── traj_utils/            # 轨迹工具
│       └── uav_simulator/             # UAV 模拟器
│           ├── fake_drone/            # 虚拟无人机
│           ├── local_sensing/         # 局部感知
│           ├── map_generator/         # 地图生成器
│           ├── mockamap/              # 模拟地图
│           ├── so3_control/           # SO3 控制器
│           └── so3_quadrotor_simulator/  # 四旋翼模拟器
│
└── requirements.txt                   # Python 依赖
```

---

## 核心模块详解

### 1. task_gen_llm - LLM 任务生成模块

**功能**：利用大语言模型将高级任务分解为可执行的子任务序列。

**核心文件**：

| 文件 | 说明 |
|------|------|
| [`task_gen_manager.py`](src/task_gen_llm/scripts/task_gen_manager.py) | ROS 服务节点，提供 `/gen_tasks` 服务，接收任务请求并调用 LLM 进行分解 |
| [`task_gen_client.py`](src/task_gen_llm/scripts/task_gen_client.py) | OpenAI API 客户端封装，处理 LLM 调用 |
| [`TaskGenSrv.srv`](src/task_gen_llm/srv/TaskGenSrv.srv) | 服务定义文件 |
| [`factory_rescue.json`](src/task_gen_llm/prompt_templates/factory_rescue.json) | 工厂救援场景的提示词模板 |

**工作模式**：
- `auto`：调用真实 LLM API
- `manual`：人在回路的交互式模式
- `preset`：使用预设的 ground-truth 响应（用于测试）

### 2. task_alloc_milp - MILP 任务分配模块

**功能**：使用混合整数线性规划（MILP）进行最优任务分配。

**核心文件**：

| 文件 | 说明 |
|------|------|
| [`task_alloc_ros.py`](src/task_alloc_milp/scripts/task_alloc_ros.py) | ROS 服务节点，提供 `/task_alloc_service` 服务 |
| [`task_alloc_solver.py`](src/task_alloc_milp/scripts/task_alloc_solver.py) | 基于 CVXPY 的 MILP 求解器 |
| [`task_alloc_dataclasses.py`](src/task_alloc_milp/scripts/task_alloc_dataclasses.py) | 数据类定义 |
| [`TaskAllocSrv.srv`](src/task_alloc_milp/srv/TaskAllocSrv.srv) | 服务定义文件 |

**优化目标**：最小化完成时间（makespan），考虑以下约束：
- 机器人能力匹配
- 任务依赖关系
- 同时性约束
- 互斥性约束

### 3. test - 主协调模块

**功能**：系统的核心协调节点，管理任务生成、分配和执行的完整流程。

**核心文件**：

| 文件 | 说明 |
|------|------|
| [`task_manager.py`](src/test/scripts/task_manager.py) | 主协调节点，协调任务生成、分配和执行 |
| [`task_database.py`](src/test/scripts/task_database.py) | 内存数据库，存储任务、机器人、对象和世界状态 |
| [`map.py`](src/test/scripts/map.py) | 地图处理模块 |
| [`marker_factory.py`](src/test/scripts/marker_factory.py) | RViz 可视化标记生成 |
| [`scripts_player.py`](src/test/scripts/scripts_player.py) | 场景脚本播放器 |

**场景配置**：
- **工厂场景**：化工厂火灾救援，包含火焰、伤员、救援站、水源等对象
- **北极场景**：北极探索任务，包含藻类、受伤动物、救援站等对象

### 4. simple_world_sim - 世界模拟模块

**功能**：模拟世界状态、对象和机器人交互。

**核心文件**：

| 文件 | 说明 |
|------|------|
| [`world_manager.py`](src/simple_world_sim/scripts/world_manager.py) | 世界状态管理器，模拟对象和机器人交互 |
| [`world_classes.py`](src/simple_world_sim/scripts/world_classes.py) | 对象和机器人的类定义 |
| [`marker_factory.py`](src/simple_world_sim/scripts/marker_factory.py) | RViz 可视化标记生成 |

### 5. gantt_ros - 甘特图可视化模块

**功能**：生成任务调度的甘特图可视化。

**核心文件**：

| 文件 | 说明 |
|------|------|
| [`gantt.py`](src/gantt_ros/scripts/gantt.py) | 甘特图生成器 |

### 6. ego_planner - UAV 轨迹规划器

**功能**：外部无人机轨迹规划器（git 子模块），提供多无人机轨迹规划能力。

**子模块**：

| 模块 | 说明 |
|------|------|
| `bspline_opt` | B样条轨迹优化 |
| `path_searching` | 动态 A* 路径搜索 |
| `plan_env` | 环境建模和栅格地图 |
| `plan_manage` | 规划管理和 FSM 状态机 |
| `traj_utils` | 轨迹工具函数 |
| `uav_simulator` | UAV 模拟器（包含 fake_drone、local_sensing、so3_control 等） |

---

## 数据流说明

系统的数据流遵循以下流程：

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              数据流示意图                                    │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  1. 任务输入                                                                │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  /script 话题                                                        │   │
│  │  格式: <type>: <description>: <remaps>                               │   │
│  │  示例: "task: extinguish {flame}: {flame}=1,2,3"                     │   │
│  └──────────────────────────────┬──────────────────────────────────────┘   │
│                                 │                                          │
│                                 ▼                                          │
│  2. 任务生成                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  task_manager 调用 /gen_tasks 服务                                    │   │
│  │  ↓                                                                   │   │
│  │  LLM 分解为子任务序列                                                  │   │
│  │  输出: 带依赖关系的子任务序列                                           │   │
│  └──────────────────────────────┬──────────────────────────────────────┘   │
│                                 │                                          │
│                                 ▼                                          │
│  3. 任务分配                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  task_manager 调用 /task_alloc_service 服务                           │   │
│  │  ↓                                                                   │   │
│  │  MILP 求解器计算最优分配                                               │   │
│  │  输出: 机器人-任务分配方案 + 时间调度                                   │   │
│  └──────────────────────────────┬──────────────────────────────────────┘   │
│                                 │                                          │
│                                 ▼                                          │
│  4. 任务执行                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  task_manager 发布到 /assign_tasks 话题                               │   │
│  │  ↓                                                                   │   │
│  │  机器人执行任务                                                        │   │
│  │  状态更新通过 /robot_state 话题反馈                                    │   │
│  └──────────────────────────────┬──────────────────────────────────────┘   │
│                                 │                                          │
│                                 ▼                                          │
│  5. 重规划                                                                │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  新资源检测 / 高优先级任务                                             │   │
│  │  ↓                                                                   │   │
│  │  触发重新分配待执行任务                                                 │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 关键 ROS 服务

| 服务 | 包 | 用途 |
|------|-----|------|
| `/gen_tasks` | task_gen_llm | 使用 LLM 将高级任务分解为子任务 |
| `/task_alloc_service` | task_alloc_milp | 最优分配子任务给机器人 |
| `/alloc_tasks` | task_alloc_milp | task_manager 使用的别名 |

### 关键 ROS 话题

| 话题 | 方向 | 用途 |
|------|------|------|
| `/assign_tasks` | 发布 | 分配任务给机器人 |
| `/robot_state` | 订阅 | 接收机器人状态更新 |
| `/script` | 订阅 | 接收场景脚本命令 |
| `/extended_vis` | 发布 | 可视化标记 |

---

## 配置说明

### LLM 配置

在 [`src/task_gen_llm/scripts/task_gen_client.py`](src/task_gen_llm/scripts/task_gen_client.py) 中配置：

```python
BASE_URL = "https://api.deepseek.com"  # API 端点
MODEL = "deepseek-chat"               # 模型名称
API_KEY = "your-api-key"              # API 密钥
```

### 场景配置

场景配置文件位于 [`src/test/files/`](src/test/files/)：

| 文件类型 | 说明 |
|----------|------|
| `*_llm.json` | LLM 输入/输出配置 |
| `*_llm_preset.json` | LLM 预设响应（用于 preset 模式） |
| `*_script.txt` | 场景脚本 |
| `*_sim.json` | 模拟配置 |
| `*.dae` | 3D 模型文件 |

### 启动文件

| 启动文件 | 用途 |
|----------|------|
| `rviz.launch` | 启动 RViz 可视化 |
| `map.launch` / `map_ice.launch` | 加载地图 |
| `sim.launch` / `sim_ice.launch` | 启动模拟器 |
| `test.launch` / `test_ice.launch` | 启动完整测试 |

---

## 运行指南

### 环境准备

1. **克隆仓库**（包含子模块）：
   ```bash
   git clone --recursive https://github.com/tcxm/DEXTER-LLM.git
   ```

2. **下载资源文件**：
   ```bash
   pip install gdown
   cd src/test/files
   gdown --id 1V2Bmm1WEoNbUUAUHH3IK0liN2aal7qyT
   gdown --id 1NmSnhFpppiwsUXZJgvqnwSe8FTANRkW3
   gdown --id 1efqZVtdo3o3a3aRRimai8UAUKuGSAaG
   gdown --id 1e_D1Q8BDsXBCWKjG14l7jcCbgHtyIzFV
   cd ../../..
   ```

3. **安装依赖**：
   ```bash
   sudo apt install ros-noetic-jsk-rviz-plugins
   sudo apt install libarmadillo-dev
   pip install -r requirements.txt
   ```

4. **编译工作区**：
   ```bash
   catkin_make
   ```

### 运行工厂场景模拟

需要打开 4 个终端，依次执行：

```bash
# 终端 1: 启动 RViz
source devel/setup.bash && roslaunch test rviz.launch

# 终端 2: 加载地图（等待 RViz 中显示地图后再继续）
source devel/setup.bash && roslaunch test map.launch

# 终端 3: 启动模拟器
source devel/setup.bash && roslaunch test sim.launch

# 终端 4: 启动测试
source devel/setup.bash && roslaunch test test.launch
```

### 运行北极场景模拟

```bash
# 终端 1: 启动 RViz
source devel/setup.bash && roslaunch test rviz.launch

# 终端 2: 加载地图
source devel/setup.bash && roslaunch test map_ice.launch

# 终端 3: 启动模拟器
source devel/setup.bash && roslaunch test sim_ice.launch

# 终端 4: 启动测试
source devel/setup.bash && roslaunch test test_ice.launch
```

### 启用真实 LLM 调用

1. 在 [`src/task_gen_llm/scripts/task_gen_client.py`](src/task_gen_llm/scripts/task_gen_client.py) 中配置 LLM 端点和凭据
2. 在 [`src/test/launch/test.launch`](src/test/launch/test.launch) 或 [`src/test/launch/test_ice.launch`](src/test/launch/test_ice.launch) 中，将 `task_gen_manager` 节点的 `mode` 参数设置为 `auto`

---

## 脚本格式

任务脚本使用以下格式：`<type>: <description>: <remaps>`

| 类型 | 示例 |
|------|------|
| 普通任务 | `task: extinguish {flame}: {flame}=1,2,3` |
| 优先级任务 | `task-p5: rescue {injured_person}: {injured_person}=1` |
| 资源 | `resource: We detected a {rescue_station}: {rescue_station}=5,5,5` |

---

## 联系信息

- [Yuxiao Zhu](mailto:yuxiao.zhu@dukekunshan.edu.cn)
- [Junfeng Chen](mailto:chenjunfeng@stu.pku.edu.cn)
- [Xintong Zhang](mailto:xintong.zhang@dukekunshan.edu.cn)
- [Meng Guo](mailto:meng.guo@pku.edu.cn)
- [Zhongkui Li](mailto:zhongkli@pku.edu.cn)

---

*本文档最后更新于 2025 年 4 月*
