#!/usr/bin/python3
"""
任务分配 ROS 服务节点

提供 /task_alloc_service 服务，接收任务分配问题（JSON 格式），
返回 MILP 求解结果。作为 ROS 服务包装层，负责数据序列化/反序列化。
"""
import rospy
import json as json_lib
from task_alloc_solver import TaskAllocSolver
from task_alloc_dataclasses import *
from task_alloc_milp.srv import *
from std_msgs.msg import String
from datetime import datetime
from pprint import pprint


class TaskAllocServer:
    """任务分配 ROS 服务服务器类

    封装 MILP 求解器，提供 ROS 服务接口。
    """

    def __init__(self):
        """初始化 ROS 服务服务器"""
        # 创建 MILP 求解器实例
        self.solver = TaskAllocSolver()
        # 注册 ROS 服务
        self.server = rospy.Service(
            "/task_alloc_service", TaskAllocSrv, self.task_alloc_service
        )
        # 日志目录参数（用于保存求解记录）
        self.log_dir = rospy.get_param("~log_dir", "None")

    def task_alloc_service(self, req: TaskAllocSrvRequest) -> TaskAllocSrvResponse:
        """处理任务分配服务请求

        Args:
            req: ROS 服务请求，包含 JSON 格式的问题定义

        Returns:
            TaskAllocSrvResponse: ROS 服务响应，包含 JSON 格式的求解结果
        """
        rospy.loginfo("\033[32mCalling MILP Solver ...\033[0m")

        # 将 JSON 请求转换为 TA_Problem 对象
        ta_problem = self.json_2_problem(req.ta_problem_json)

        # 调用 MILP 求解器
        ta_solution = self.solver.solve(ta_problem)

        # 将求解结果转换为 JSON
        ta_solution_json = self.solution_2_json(ta_solution)

        # 记录日志（如果配置了日志目录）
        if self.log_dir != "None":
            self.log(ta_problem, ta_solution)

        rospy.loginfo(f"\033[32mSolution Received\033[0m")
        return TaskAllocSrvResponse(ta_solution_json, True)

    def log(self, ta_problem: TA_Problem, ta_solution: TA_Solution):
        """记录求解日志到文件

        Args:
            ta_problem: 任务分配问题
            ta_solution: 求解结果
        """
        # 使用时间戳命名日志文件
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S_%f")
        with open(f"{self.log_dir}milp_{timestamp}_log.txt", "w") as f:
            f.write("Problem:\n")
            pprint(ta_problem.__dict__, stream=f)
            f.write("\nSolution:\n")
            pprint(ta_solution.__dict__, stream=f)

    def json_2_problem(self, json_str: str) -> TA_Problem:
        """将 JSON 字符串转换为 TA_Problem 对象

        Args:
            json_str: JSON 格式的问题定义字符串

        Returns:
            TA_Problem: 任务分配问题对象
        """
        data = json_lib.loads(json_str)
        ta_problem = TA_Problem()

        # 解析元任务列表
        for meta_task_data in data["meta_tasks"]:
            meta_task = MetaTask(
                id=meta_task_data["id"],
                location=tuple(meta_task_data["location"]),
                required_robot_type=meta_task_data["required_robot_type"],
                action=meta_task_data["action"],
                duration=meta_task_data["duration"],
                belong_to=meta_task_data["belong_to"],
            )
            ta_problem.meta_tasks.append(meta_task)

        # 解析机器人列表
        for robot_data in data["robots"]:
            robot = Robot(
                id=int(robot_data["id"]),
                type=robot_data["type"],
                initial_location=tuple(robot_data["initial_location"]),
                free_time=float(robot_data["free_time"]),
                speed=float(robot_data["speed"]),
            )
            ta_problem.robots.append(robot)

        # 解析约束条件（将列表转换为元组）
        ta_problem.task_dependencies = [tuple(dep) for dep in data["task_dependencies"]]
        ta_problem.task_simultaneity = [tuple(sim) for sim in data["task_simultaneity"]]
        ta_problem.task_consistency = [tuple(con) for con in data["task_consistency"]]
        ta_problem.task_exclusivity = [tuple(exc) for exc in data["task_exclusivity"]]

        return ta_problem

    def solution_2_json(self, solution: TA_Solution) -> str:
        """将 TA_Solution 对象转换为 JSON 字符串

        Args:
            solution: 任务分配求解结果

        Returns:
            str: JSON 格式的结果字符串
        """
        data = {
            "robot_schedule": {},
            "task_dependencies": solution.task_dependencies,
            "task_simultaneity": solution.task_simultaneity,
            "T_max": solution.T_max,
        }

        # 将 MetaTask 对象序列化为字典
        for robot_id, meta_tasks in solution.robot_schedule.items():
            data["robot_schedule"][robot_id] = [
                {
                    "id": meta_task.id,
                    "location": list(meta_task.location),
                    "required_robot_type": meta_task.required_robot_type,
                    "action": meta_task.action,
                    "duration": meta_task.duration,
                    "belong_to": meta_task.belong_to,
                }
                for meta_task in meta_tasks
            ]

        return json_lib.dumps(data)


if __name__ == "__main__":
    # 初始化 ROS 节点
    rospy.init_node("task_alloc_server")
    # 创建服务服务器
    TaskAllocServer()
    # 进入 ROS 事件循环
    rospy.spin()
