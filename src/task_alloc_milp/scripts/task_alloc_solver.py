import cvxpy as cp
import numpy as np
from task_alloc_dataclasses import *


class TaskAllocSolver:
    """任务分配求解器类

    使用混合整数线性规划（MILP）求解多机器人任务分配问题。
    基于 CVXPY 建模，使用 GUROBI 求解器。
    """

    def __init__(self):
        """初始化求解器"""
        pass

    def solve(self, p: TA_Problem) -> TA_Solution:
        """求解任务分配问题

        Args:
            p: 任务分配问题定义，包含任务、机器人和约束条件

        Returns:
            TA_Solution: 求解结果，包含各机器人的任务调度和最优完成时间
                        若无可行解，返回 T_max = -1
        """
        # 大M法常数设置
        M = 500  # 大M常数，用于线性化逻辑约束
        E = 0.01  # 小常数，用于数值稳定性（避免浮点精度问题）

        # 问题规模
        num_tasks = len(p.meta_tasks)   # 任务数量
        num_robots = len(p.robots)      # 机器人数量

        # ID 映射：全局任务ID <-> 局部索引（0, 1, 2, ...）
        task_id_to_local_id = {task.id: idx for idx, task in enumerate(p.meta_tasks)}
        local_id_to_task_id = {idx: task.id for idx, task in enumerate(p.meta_tasks)}

        # ==================== 数据预处理 ====================

        # 任务位置坐标 (num_tasks, 2)
        tasks = np.array([task.location for task in p.meta_tasks])
        # 机器人初始位置 (num_robots, 2)
        robots = np.array([robot.initial_location for robot in p.robots])
        # 机器人空闲时间 (num_robots,)
        robots_free_time = np.array([robot.free_time for robot in p.robots])
        # 任务执行时间 (num_tasks,)
        execution_times = np.array([task.duration for task in p.meta_tasks])

        # 任务依赖关系：{task_id: [dep_task_id1, dep_task_id2, ...]}
        task_dependencies = {
            task.id: [dep.id for dep in p.meta_tasks if (dep.id, task.id) in p.task_dependencies]
            for task in p.meta_tasks
        }

        # 可执行性矩阵 (num_robots, num_tasks)
        # executablity[i, j] = 1 表示机器人 i 可以执行任务 j（类型匹配）
        executablity = np.zeros((num_robots, num_tasks))
        for j in range(num_tasks):
            for i in range(num_robots):
                if p.meta_tasks[j].required_robot_type == p.robots[i].type:
                    executablity[i, j] = 1

        # 将全局ID的约束转换为局部索引
        # 同时性约束：任务j和任务k必须同时开始
        simultaneous_tasks = [(task_id_to_local_id[t1], task_id_to_local_id[t2])
                              for t1, t2 in p.task_simultaneity]
        # 一致性约束：任务j和任务k必须由同一机器人执行
        same_robot_tasks = [(task_id_to_local_id[t1], task_id_to_local_id[t2])
                            for t1, t2 in p.task_consistency]
        # 互斥约束：任务j和任务k必须由不同机器人执行
        different_robot_tasks = [(task_id_to_local_id[t1], task_id_to_local_id[t2])
                                 for t1, t2 in p.task_exclusivity]

        # ==================== 决策变量定义 ====================

        # x[i, j] = 1 表示机器人 i 执行任务 j（二进制变量）
        x = cp.Variable((num_robots, num_tasks), boolean=True)
        # y[j, k] = 1 表示任务 j 完成后直接衔接任务 k（二进制变量）
        y = cp.Variable((num_tasks, num_tasks), boolean=True)
        # z[j, k] = 1 表示任务 j 在任务 k 之前开始（二进制变量）
        z = cp.Variable((num_tasks, num_tasks), boolean=True)
        # t[j] 表示任务 j 的开始时间（连续变量）
        t = cp.Variable(num_tasks)
        # T_max 表示所有任务的完成时间（makespan，连续变量）
        T_max = cp.Variable()

        # ==================== 参数计算 ====================

        # 任务间移动时间矩阵 (num_tasks, num_tasks)
        travel_times = np.zeros((num_tasks, num_tasks))
        # 机器人到首个任务的移动时间 (num_robots, num_tasks)
        initial_travel_times = np.zeros((num_robots, num_tasks))
        # 可执行性矩阵
        a = np.zeros((num_robots, num_tasks))
        # 机器人速度（取第一个机器人的速度，假设所有机器人速度相同）
        velocity = [robot.speed for robot in p.robots][0]

        # 计算任务之间的移动时间（欧氏距离 / 速度）
        for i in range(num_tasks):
            for j in range(num_tasks):
                travel_times[i, j] = np.linalg.norm(tasks[i] - tasks[j]) / velocity

        # 计算机器人到任务的初始移动时间
        for i in range(num_robots):
            for j in range(num_tasks):
                initial_travel_times[i, j] = np.linalg.norm(robots[i] - tasks[j]) / velocity

        # 设置可执行性矩阵
        a = executablity

        # ==================== 目标函数 ====================

        # 最小化最大完成时间（makespan）
        objective = cp.Minimize(T_max)

        # ==================== 约束条件 ====================

        constraints = []

        # ---- 基本分配约束 ----

        # 每个任务必须且只能分配给一个机器人
        for j in range(num_tasks):
            constraints.append(cp.sum(x[:, j]) == 1)

        # 可执行性约束：只有类型匹配的机器人才能执行任务
        for i in range(num_robots):
            for j in range(num_tasks):
                constraints.append(x[i, j] <= a[i, j] + E)

        # ---- 特殊任务关系约束 ----

        # 同时执行约束：任务 j 和 k 的开始时间相同
        for j, k in simultaneous_tasks:
            constraints.append(t[j] <= t[k] + 3 * E)
            constraints.append(t[k] <= t[j] + 3 * E)

        # 同时执行的任务不能由同一机器人执行（需要不同机器人协作）
        for i in range(num_robots):
            for j, k in simultaneous_tasks:
                constraints.append(x[i, j] + x[i, k] <= 1)

        # 同一机器人执行约束（一致性约束）
        for j, k in same_robot_tasks:
            for i in range(num_robots):
                constraints.append(x[i, j] == x[i, k])

        # 不同机器人执行约束（互斥约束）
        for j, k in different_robot_tasks:
            for i in range(num_robots):
                constraints.append(x[i, j] + x[i, k] <= 1)

        # ---- 时间顺序约束（大M法）----

        # 定义 z[j, k] 的含义：z[j, k] = 1 表示任务 j 在任务 k 之前开始
        # 如果 z[j, k] = 1，则 t[j] <= t[k] - E
        for j in range(num_tasks):
            for k in range(num_tasks):
                if j != k:
                    constraints.append(t[j] <= t[k] - E + M * (1 - z[j, k]))

        # 如果 z[j, k] = 0，则 t[j] >= t[k] + E
        for j in range(num_tasks):
            for k in range(num_tasks):
                if j != k:
                    constraints.append(t[j] >= t[k] + E - M * z[j, k])

        # ---- 任务衔接约束 ----

        # 如果机器人从任务 j 移动到任务 k（y[j, k] = 1），
        # 则任务 j 和 k 必须由同一机器人执行
        for i in range(num_robots):
            for j in range(num_tasks):
                for k in range(num_tasks):
                    if j != k:
                        constraints.append(x[i, j] <= x[i, k] + M * (1 - y[j, k]))
                        constraints.append(x[i, j] >= x[i, k] - M * (1 - y[j, k]))

        # 时间推进约束：任务 k 的开始时间 >= 任务 j 完成时间 + 移动时间
        for j in range(num_tasks):
            for k in range(num_tasks):
                if j != k:
                    constraints.append(
                        t[k] >= t[j] + execution_times[j] + travel_times[j, k] - M * (1 - y[j, k])
                    )

        # ---- 辅助变量约束（禁止任务跳跃）----

        # z_aux[i, j, l, k] = 1 表示：任务 j 在 l 前，且 l 在 k 前，且机器人 i 执行 l
        # 即机器人 i 在任务 j 和 k 之间执行任务 l
        z_aux = {}
        for i in range(num_robots):
            for j in range(num_tasks):
                for k in range(num_tasks):
                    if j != k:
                        for l in range(num_tasks):
                            if l != j and l != k:
                                z_aux[(i, j, l, k)] = cp.Variable(boolean=True)
                                # z_aux <= z[j, l], z_aux <= x[i, l], z_aux <= z[l, k]
                                constraints.append(z_aux[(i, j, l, k)] <= z[j, l])
                                constraints.append(z_aux[(i, j, l, k)] <= x[i, l])
                                constraints.append(z_aux[(i, j, l, k)] <= z[l, k])
                                # z_aux >= z[j, l] + x[i, l] + z[l, k] - 2
                                constraints.append(
                                    z_aux[(i, j, l, k)] >= z[j, l] + x[i, l] + z[l, k] - 2
                                )

        # 如果 y[j, k] = 0，则机器人至少有一个任务在 j 和 k 之间
        # 这确保任务序列的连续性，防止不合理的任务跳跃
        for i in range(num_robots):
            for j in range(num_tasks):
                for k in range(num_tasks):
                    if j != k:
                        constraints.append(
                            sum(z_aux[(i, j, l, k)] for l in range(num_tasks) if l != j and l != k)
                            >= 1 - M * (3 - z[j, k] - x[i, j] - x[i, k] + y[j, k])
                        )

        # ---- 边界约束 ----

        # 任务开始时间不得早于机器人空闲时间 + 初始移动时间
        for i in range(num_robots):
            for j in range(num_tasks):
                constraints.append(
                    t[j] >= robots_free_time[i] + initial_travel_times[i, j] - M * (1 - x[i, j])
                )

        # 前置依赖约束：任务的开始时间 >= 依赖任务的完成时间 + 移动时间
        for task, dependencies in task_dependencies.items():
            task_idx = task_id_to_local_id[task]
            for dep in dependencies:
                dep_idx = task_id_to_local_id[dep]
                constraints.append(
                    t[task_idx] >= t[dep_idx] + execution_times[dep_idx] + travel_times[dep_idx, task_idx]
                )

        # 完成时间约束：所有任务必须在 T_max 之前完成
        for j in range(num_tasks):
            constraints.append(t[j] + execution_times[j] <= T_max)

        # 非负约束
        constraints.append(t >= 0)
        constraints.append(T_max >= 0)

        # ==================== 求解 ====================

        # 构建 CVXPY 问题
        self.problem = cp.Problem(objective, constraints)

        # 第一阶段：快速获得可行解（允许较大的 MIPGap）
        self.problem.solve(solver=cp.GUROBI, reoptimize=True, MIPGap=0.99)

        # 第二阶段：在第一阶段结果附近精细优化
        max_t = np.max(t.value)
        self.problem.constraints.append(t <= max_t)  # 添加上界约束加速求解
        self.problem.solve(solver=cp.GUROBI, reoptimize=True, MIPGap=0.2, TIME_LIMIT=30)

        # ==================== 结果解析 ====================

        # 检查是否有解
        if t.value is None:
            print("No solution found")
            return TA_Solution({}, [], [], -1)

        # 构建机器人任务调度方案
        robot_schedule = {}
        for i in range(num_robots):
            robot_schedule[p.robots[i].id] = []
            for j in range(num_tasks):
                if x[i, j].value == 1:  # 机器人 i 执行任务 j
                    robot_schedule[p.robots[i].id].append(p.meta_tasks[j])

        self.T_max = T_max.value

        # 打印各任务的开始和完成时间（用于调试）
        for j in range(num_tasks):
            start_time = t.value[j]
            finish_time = start_time + execution_times[j]
            print(f"Task ID {p.meta_tasks[j].id}: start_time = {start_time:.2f}, finish_time = {finish_time:.2f}")

        return TA_Solution(robot_schedule, p.task_dependencies, p.task_simultaneity, float(self.T_max))


if __name__ == "__main__":
    # 示例用法：工厂火灾救援场景
    meta_tasks = [
        MetaTask(id=221, location=(6.3, 12.8, 1.0), required_robot_type='operating_drone',
                 action='lift_and_hold {injured_person}', duration=10.0, belong_to=220),
        MetaTask(id=222, location=(6.3, 12.8, 1.0), required_robot_type='transporting_cart',
                 action='stop_under {injured_person}', duration=10.0, belong_to=220),
        MetaTask(id=223, location=(6.3, 12.8, 1.0), required_robot_type='operating_drone',
                 action='lay_down {injured_person}', duration=10.0, belong_to=220),
        MetaTask(id=224, location=(3.5, -19.0, 1.0), required_robot_type='transporting_cart',
                 action='move_to {rescue_station}', duration=10.0, belong_to=220)
    ]
    robots = [
        Robot(id=0, type='fire_extinguishing_drone', initial_location=(-20.9, -6.4, 1.0),
              free_time=36.93507375910818, speed=1.0),
        Robot(id=1, type='fire_extinguishing_drone', initial_location=(-17.1, -7.5, 1.0),
              free_time=28.75929085072968, speed=1.0),
        Robot(id=2, type='fire_extinguishing_cart', initial_location=(-12.0, -5.5, 1.0),
              free_time=27.3053000101981, speed=1.0),
        Robot(id=3, type='fire_extinguishing_cart', initial_location=(-17.0, -10.0, 1.0),
              free_time=9.620228770293025, speed=1.0),
        Robot(id=4, type='transporting_cart', initial_location=(-3.5, -19.0, 1.0),
              free_time=95.1881388549983, speed=1.0),
        Robot(id=5, type='transporting_cart', initial_location=(-3.5, -19.0, 1.0),
              free_time=46.48143698071554, speed=1.0),
        Robot(id=6, type='operating_drone', initial_location=(1.6, 5.4, 1.0),
              free_time=70.26095186580041, speed=1.0),
        Robot(id=7, type='operating_drone', initial_location=(1.6, 7.4, 1.0),
              free_time=21.37018186847064, speed=1.0)
    ]
    # 约束定义
    task_consistency = [(223, 221), (224, 222)]      # 任务 223 和 221 由同一机器人执行，224 和 222 由同一机器人执行
    task_dependencies = [(221, 223), (222, 223), (223, 224)]  # 前置依赖关系
    task_exclusivity = []                            # 无互斥约束
    task_simultaneity = []                           # 无同时性约束

    problem = TA_Problem(
        robots=robots,
        meta_tasks=meta_tasks,
        task_dependencies=task_dependencies,
        task_simultaneity=task_simultaneity,
        task_consistency=task_consistency,
        task_exclusivity=task_exclusivity
    )

    solver = TaskAllocSolver()
    solution = solver.solve(problem)
    from pprint import pprint
    pprint(solution)
