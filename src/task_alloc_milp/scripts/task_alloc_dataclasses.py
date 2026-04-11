from typing import *
from dataclasses import dataclass, field


@dataclass
class MetaTask:
    """元任务数据类，表示任务分配的基本单元

    通常由 LLM 任务分解模块生成，包含任务的位置、所需机器人类型、执行时间等信息。
    """
    id: Union[str, int]          # 任务唯一标识符
    location: tuple              # 任务位置坐标 (x, y, z)
    required_robot_type: str     # 执行该任务所需的机器人类型
    action: str                  # 动作描述（如 "lift_and_hold {injured_person}"）
    duration: int                # 任务执行持续时间
    belong_to: Union[str, int]   # 所属的高层任务ID（用于追踪任务来源）


@dataclass
class Robot:
    """机器人数据类，描述执行任务的机器人资源

    包含机器人的位置、类型、可用时间等信息，支持动态重规划场景。
    """
    id: Union[str, int]      # 机器人唯一标识符
    type: str                # 机器人类型（如 'operating_drone', 'transporting_cart'）
    initial_location: tuple  # 机器人初始位置坐标 (x, y, z)
    free_time: float         # 机器人可开始新任务的时间（支持动态重规划）
    speed: float = 1.0       # 机器人移动速度（默认1.0，用于计算移动时间）


@dataclass
class TA_Problem:
    """任务分配问题定义类

    封装完整的任务分配问题，包括待分配任务、可用机器人以及各种约束条件。
    """
    meta_tasks: list = field(default_factory=list)  # 待分配的元任务列表
    # 任务依赖约束：(task1, task2) 表示 task1 必须在 task2 之前完成
    task_dependencies: List[Tuple[int, int]] = field(default_factory=list)
    # 任务同时性约束：(task1, task2) 表示 task1 和 task2 必须同时开始执行
    task_simultaneity: List[Tuple[int, int]] = field(default_factory=list)
    # 任务一致性约束：(task1, task2) 表示 task1 和 task2 必须由同一机器人执行
    task_consistency: List[Tuple[int, int]] = field(default_factory=list)
    # 任务互斥约束：(task1, task2) 表示 task1 和 task2 必须由不同机器人执行
    task_exclusivity: List[Tuple[int, int]] = field(default_factory=list)
    robots: list = field(default_factory=list)  # 可用机器人列表


@dataclass
class TA_Solution:
    """任务分配求解结果类

    包含求解后的机器人任务调度方案、约束关系保留以及最优完成时间。
    """
    robot_schedule: Dict[int, List[MetaTask]] = field(default_factory=dict)  # 各机器人的任务调度序列 {robot_id: [task1, task2, ...]}
    task_dependencies: List[Tuple[int, int]] = field(default_factory=list)   # 保留的任务依赖关系
    task_simultaneity: List[Tuple[int, int]] = field(default_factory=list)   # 保留的任务同时性约束
    T_max: float = 0  # 最优完成时间（makespan），-1 表示无解