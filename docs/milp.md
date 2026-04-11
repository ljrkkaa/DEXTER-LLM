# MILP 任务分配设计说明

## 概述

本文档描述 DEXTER-LLM 系统中基于混合整数线性规划（MILP）的多机器人任务分配模块的设计与实现。该模块负责将一组元任务（MetaTasks）最优地分配给异构机器人团队，同时考虑任务依赖、同时性约束、资源互斥等复杂约束条件。

### 核心设计目标

1. **最优分配**：最小化任务完成时间（makespan）
2. **异构机器人支持**：根据机器人类型和任务需求匹配
3. **复杂约束处理**：支持任务依赖、同时执行、同一机器人执行、互斥执行等约束
4. **实时求解**：通过两阶段优化策略平衡求解质量与计算时间

### 架构位置

```
task_manager.py (调用方)
    ↓ 通过 ROS Service (/task_alloc_service)
task_alloc_ros.py (ROS 服务包装)
    ↓ 数据转换
task_alloc_solver.py (核心求解器)
    ↓ 调用 CVXPY + GUROBI
TA_Solution (分配结果)
```

---

## 数据结构

### 核心数据类

模块使用四个数据类组织输入输出数据：

#### MetaTask（元任务）

```python
@dataclass
class MetaTask:
    id: Union[str, int]          # 任务唯一标识
    location: tuple              # 任务位置 (x, y, z)
    required_robot_type: str     # 所需机器人类型
    action: str                  # 动作描述
    duration: int                # 执行持续时间
    belong_to: Union[str, int]   # 所属高层任务ID
```

**作用**：表示任务分配的基本单元，通常由 LLM 任务分解模块生成。

#### Robot（机器人）

```python
@dataclass
class Robot:
    id: Union[str, int]          # 机器人唯一标识
    type: str                    # 机器人类型
    initial_location: tuple      # 初始位置 (x, y, z)
    free_time: float             # 可开始新任务的时间
    speed: float = 1.0           # 移动速度
```

**作用**：描述执行任务的机器人资源，`free_time` 支持动态重规划场景。

#### TA_Problem（问题定义）

```python
@dataclass
class TA_Problem:
    meta_tasks: list                    # 待分配任务列表
    robots: list                        # 可用机器人列表
    task_dependencies: List[Tuple]      # 前置依赖 (task1, task2)
    task_simultaneity: List[Tuple]      # 同时执行 (task1, task2)
    task_consistency: List[Tuple]       # 同机器人 (task1, task2)
    task_exclusivity: List[Tuple]       # 互斥执行 (task1, task2)
```

**作用**：封装完整的任务分配问题，支持四种约束类型。

#### TA_Solution（求解结果）

```python
@dataclass
class TA_Solution:
    robot_schedule: Dict[int, List[MetaTask]]  # 各机器人任务序列
    task_dependencies: List[Tuple]             # 保留的依赖关系
    task_simultaneity: List[Tuple]             # 保留的同时性
    T_max: float                               # 完成时间
```

---

## 变量定义

### 决策变量

| 变量 | 类型 | 维度 | 含义 |
|------|------|------|------|
| `x[i,j]` | 二进制 | (num_robots, num_tasks) | 机器人 i 是否执行任务 j |
| `y[j,k]` | 二进制 | (num_tasks, num_tasks) | 任务 j 完成后是否直接衔接任务 k |
| `z[j,k]` | 二进制 | (num_tasks, num_tasks) | 任务 j 是否在任务 k 之前开始 |
| `t[j]` | 连续 | (num_tasks,) | 任务 j 的开始时间 |
| `T_max` | 连续 | 标量 | 所有任务的完成时间（makespan） |

### 辅助变量

| 变量 | 类型 | 维度 | 含义 |
|------|------|------|------|
| `z_aux[i,j,l,k]` | 二进制 | 4D | 机器人 i 在任务 j 和 k 之间执行任务 l 的指示变量 |

### 输入参数（常量）

| 参数 | 计算方式 | 含义 |
|------|----------|------|
| `travel_times[j,k]` | $\|location_j - location_k\| / velocity$ | 任务间移动时间 |
| `initial_travel_times[i,j]` | $\|robot_i - task_j\| / velocity$ | 机器人到首个任务移动时间 |
| `executablity[i,j]` | 0 或 1 | 机器人 i 是否能执行任务 j（类型匹配） |
| `execution_times[j]` | MetaTask.duration | 任务执行持续时间 |

---

## 约束条件

### 1. 基本分配约束

**每个任务必须分配给且仅一个机器人：**

```python
for j in range(num_tasks):
    constraints.append(cp.sum(x[:, j]) == 1)
```

**可执行性约束**（只有匹配类型的机器人才能执行）：

```python
for i in range(num_robots):
    for j in range(num_tasks):
        constraints.append(x[i, j] <= a[i, j] + E)
```

其中 `a[i,j]` 是 executablity 矩阵，`E` 是小常数（0.01）用于数值稳定。

### 2. 特殊任务关系约束

**同时执行约束**（任务 j 和 k 同时开始）：

```python
for j, k in simultaneous_tasks:
    constraints.append(t[j] <= t[k] + 3*E)
    constraints.append(t[k] <= t[j] + 3*E)

# 同时执行的任务不能由同一机器人执行
for i in range(num_robots):
    for j, k in simultaneous_tasks:
        constraints.append(x[i, j] + x[i, k] <= 1)
```

**同一机器人执行约束**（一致性约束）：

```python
for j, k in same_robot_tasks:
    for i in range(num_robots):
        constraints.append(x[i, j] == x[i, k])
```

**互斥执行约束**（必须由不同机器人执行）：

```python
for j, k in different_robot_tasks:
    for i in range(num_robots):
        constraints.append(x[i, j] + x[i, k] <= 1)
```

### 3. 时间顺序约束

**二元顺序变量定义**：使用大M法将逻辑关系转化为线性约束

```python
# 如果 z[j,k] = 1，则 t[j] <= t[k] - E
for j in range(num_tasks):
    for k in range(num_tasks):
        if j != k:
            constraints.append(t[j] <= t[k] - E + M * (1 - z[j, k]))

# 如果 z[j,k] = 0，则 t[j] >= t[k] + E
for j in range(num_tasks):
    for k in range(num_tasks):
        if j != k:
            constraints.append(t[j] >= t[k] + E - M * z[j, k])
```

其中 `M=500` 是大M常数，`E=0.01` 是小常数。

### 4. 任务衔接约束

**衔接变量与分配变量的关系**：

```python
for i in range(num_robots):
    for j in range(num_tasks):
        for k in range(num_tasks):
            if j != k:
                constraints.append(x[i, j] <= x[i, k] + M*(1 - y[j, k]))
                constraints.append(x[i, j] >= x[i, k] - M*(1 - y[j, k]))
```

**时间推进约束**（任务 k 必须在任务 j 完成后才能开始）：

```python
for j in range(num_tasks):
    for k in range(num_tasks):
        if j != k:
            constraints.append(
                t[k] >= t[j] + execution_times[j] + travel_times[j, k] - M * (1 - y[j, k])
            )
```

### 5. 辅助变量约束

`z_aux[i,j,l,k]` 表示"机器人 i 执行 j→l→k 序列"的指示变量：

```python
z_aux[(i, j, l, k)] <= z[j, l]
z_aux[(i, j, l, k)] <= x[i, l]
z_aux[(i, j, l, k)] <= z[l, k]
z_aux[(i, j, l, k)] >= z[j, l] + x[i, l] + z[l, k] - 2
```

**禁止跳过的约束**：

```python
for i in range(num_robots):
    for j in range(num_tasks):
        for k in range(num_tasks):
            if j != k:
                constraints.append(
                    sum(z_aux[(i, j, l, k)] for l in range(num_tasks) if l != j and l != k)
                    >= 1 - M * (3 - z[j, k] - x[i, j] - x[i, k] + y[j, k])
                )
```

### 6. 边界约束

**初始可用时间约束**：

```python
for i in range(num_robots):
    for j in range(num_tasks):
        constraints.append(
            t[j] >= robots_free_time[i] + initial_travel_times[i, j] - M * (1 - x[i, j])
        )
```

**前置依赖约束**：

```python
for task, dependencies in task_dependencies.items():
    task_idx = task_id_to_local_id[task]
    for dep in dependencies:
        dep_idx = task_id_to_local_id[dep]
        constraints.append(
            t[task_idx] >= t[dep_idx] + execution_times[dep_idx] + travel_times[dep_idx, task_idx]
        )
```

**完成时间约束**：

```python
for j in range(num_tasks):
    constraints.append(t[j] + execution_times[j] <= T_max)
constraints.append(t >= 0)
constraints.append(T_max >= 0)
```

---

## 目标函数

### 优化目标

最小化最大完成时间（makespan）：

```python
objective = cp.Minimize(T_max)
```

这确保所有机器人尽可能早地完成分配的任务，而非仅优化单个机器人的完成时间。

### 求解策略

采用**两阶段优化**平衡求解质量与计算时间：

```python
# 第一阶段：快速获得可行解
self.problem.solve(solver=cp.GUROBI, reoptimize=True, MIPGap=0.99)

# 第二阶段：在第一阶段结果附近精细优化
max_t = np.max(t.value)
self.problem.constraints.append(t <= max_t)
self.problem.solve(solver=cp.GUROBI, reoptimize=True, MIPGap=0.2, TIME_LIMIT=30)
```

| 阶段 | MIPGap | 时间限制 | 目的 |
|------|--------|----------|------|
| 第一阶段 | 0.99 | 无 | 快速获得上界 |
| 第二阶段 | 0.20 | 30秒 | 在约束范围内优化 |

---

## 求解流程

### 完整求解流程图

```
┌─────────────────┐
│   TA_Problem    │
│  (问题定义)      │
└────────┬────────┘
         ↓
┌─────────────────┐
│  数据预处理      │
│ • 位置坐标转换   │
│ • 约束映射到局部ID│
│ • 计算移动时间   │
└────────┬────────┘
         ↓
┌─────────────────┐
│  构建 CVXPY 模型 │
│ • 定义决策变量   │
│ • 添加约束条件   │
│ • 设置目标函数   │
└────────┬────────┘
         ↓
┌─────────────────┐
│   GUROBI 求解   │
│ • 第一阶段快速解 │
│ • 第二阶段优化   │
└────────┬────────┘
         ↓
┌─────────────────┐
│   解析结果      │
│ • 提取分配方案   │
│ • 构建调度序列   │
└────────┬────────┘
         ↓
┌─────────────────┐
│   TA_Solution   │
│  (求解结果)      │
└─────────────────┘
```

### 关键步骤详解

#### 1. 数据预处理

```python
# ID 映射（全局 ID → 局部索引）
task_id_to_local_id = {task.id: idx for idx, task in enumerate(p.meta_tasks)}
local_id_to_task_id = {idx: task.id for idx, task in enumerate(p.meta_tasks)}

# 约束映射到局部索引
simultaneous_tasks = [(task_id_to_local_id[t1], task_id_to_local_id[t2]) 
                      for t1, t2 in p.task_simultaneity]

# 可执行性矩阵计算
executablity = np.zeros((num_robots, num_tasks))
for j in range(num_tasks):
    for i in range(num_robots):
        if p.meta_tasks[j].required_robot_type == p.robots[i].type:
            executablity[i, j] = 1
```

#### 2. 结果解析

```python
if t.value is None:
    return TA_Solution({}, [], [], -1)  # 无解

robot_schedule = {}
for i in range(num_robots):
    robot_schedule[p.robots[i].id] = []
    for j in range(num_tasks):
        if x[i, j].value == 1:  # 机器人 i 执行任务 j
            robot_schedule[p.robots[i].id].append(p.meta_tasks[j])

return TA_Solution(robot_schedule, p.task_dependencies, p.task_simultaneity, float(T_max.value))
```

---

## 示例

### 救援任务分配示例

**场景**：工厂火灾救援，需要运送受伤人员

```python
# 任务定义（由 LLM 分解生成）
meta_tasks = [
    MetaTask(id=221, location=(6.3, 12.8, 1.0), 
             required_robot_type='operating_drone', 
             action='lift_and_hold {injured_person}', duration=10.0, belong_to=220),
    MetaTask(id=222, location=(6.3, 12.8, 1.0), 
             required_robot_type='transporting_cart', 
             action='stop_under {injured_person}', duration=10.0, belong_to=220),
    MetaTask(id=223, location=(6.3, 12.8, 1.0), 
             required_robot_type='operating_drone', 
             action='lay_down {injured_person}', duration=10.0, belong_to=220),
    MetaTask(id=224, location=(3.5, -19.0, 1.0), 
             required_robot_type='transporting_cart', 
             action='move_to {rescue_station}', duration=10.0, belong_to=220)
]

# 机器人资源
robots = [
    Robot(id=4, type='transporting_cart', initial_location=(-3.5, -19.0, 1.0), 
          free_time=95.19, speed=1.0),
    Robot(id=5, type='transporting_cart', initial_location=(-3.5, -19.0, 1.0), 
          free_time=46.48, speed=1.0),
    Robot(id=6, type='operating_drone', initial_location=(1.6, 5.4, 1.0), 
          free_time=70.26, speed=1.0),
    Robot(id=7, type='operating_drone', initial_location=(1.6, 7.4, 1.0), 
          free_time=21.37, speed=1.0)
]

# 约束定义
task_dependencies = [(221, 223), (222, 223), (223, 224)]  # 221→223→224, 222→223
task_consistency = [(223, 221), (224, 222)]  # 223和221同机器人, 224和222同机器人
```

**求解结果**：

```
Task ID 221: start_time = 21.37, finish_time = 31.37  (drone 7)
Task ID 222: start_time = 46.48, finish_time = 56.48  (cart 5)
Task ID 223: start_time = 56.48, finish_time = 66.48  (drone 7, 等待222完成后执行)
Task ID 224: start_time = 66.48, finish_time = 76.48  (cart 5, 与223配合运送)

T_max = 76.48
```

**分配方案**：
- Drone 7：执行 221（抬起伤员）→ 223（放下伤员）
- Cart 5：执行 222（移动到伤员下方）→ 224（运送到救援站）

---

## 接口说明

### ROS 服务接口

**服务名称**：`/task_alloc_service`

**请求格式**（JSON 字符串）：

```json
{
    "meta_tasks": [...],
    "robots": [...],
    "task_dependencies": [[221, 223], [222, 223]],
    "task_simultaneity": [],
    "task_consistency": [[223, 221], [224, 222]],
    "task_exclusivity": []
}
```

**响应格式**（JSON 字符串）：

```json
{
    "robot_schedule": {
        "4": [...],
        "7": [...]
    },
    "task_dependencies": [[221, 223], [222, 223]],
    "task_simultaneity": [],
    "T_max": 76.48
}
```

### 直接调用接口

```python
from task_alloc_solver import TaskAllocSolver
from task_alloc_dataclasses import TA_Problem, MetaTask, Robot

solver = TaskAllocSolver()
problem = TA_Problem(meta_tasks=..., robots=..., task_dependencies=...)
solution = solver.solve(problem)

print(f"完成时间: {solution.T_max}")
for robot_id, tasks in solution.robot_schedule.items():
    print(f"机器人 {robot_id}: {[t.id for t in tasks]}")
```

---

## 注意事项

1. **求解器依赖**：需要安装 Gurobi 11.0.3 并配置有效许可证
2. **数值稳定性**：大M法中的 `M=500` 需根据问题规模调整
3. **时间限制**：第二阶段优化硬限制 30 秒，复杂问题可能未达最优
4. **无解处理**：当约束冲突时返回 `T_max = -1`，调用方需处理
