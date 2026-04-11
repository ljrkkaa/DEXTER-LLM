#!/usr/bin/python3
import rospy
import json as json_lib
import pprint
from task_alloc_milp.srv import *

SIMPLE_EXAMPLE_PROBLEM = """
{
    "robots": [
        {"id": 0, "type": "1", "initial_location": [0, 10], "speed": 1.0, "free_time": 0},
        {"id": 1, "type": "1", "initial_location": [-10, 10], "speed": 1.0, "free_time": 0},
        {"id": 2, "type": "1", "initial_location": [-20, 10], "speed": 1.0, "free_time": 0}
    ],
    "meta_tasks": [
        {"id": 0, "location": [10, 10], "required_robot_type": "1", "action": "action1", "duration": 2, "belong_to": 0},
        {"id": 1, "location": [10, 10], "required_robot_type": "1", "action": "action2", "duration": 2, "belong_to": 0},
        {"id": 2, "location": [10, 10], "required_robot_type": "1", "action": "action3", "duration": 2, "belong_to": 0},
        {"id": 3, "location": [10, 10], "required_robot_type": "1", "action": "action4", "duration": 2, "belong_to": 0},
        {"id": 4, "location": [10, 10], "required_robot_type": "1", "action": "action5", "duration": 2, "belong_to": 0},
        {"id": 5, "location": [10, 10], "required_robot_type": "1", "action": "action6", "duration": 2, "belong_to": 0}
    ],
    "task_dependencies": [[1, 0]],
    "task_simultaneity": [[1, 2]],
    "task_consistency": [[3, 4]],
    "task_exclusivity": [[0, 5]]
}
"""

LARGE_EXAMPLE_PROBLEM = """
{
    "robots": [
        {"id": 0, "type": "1", "initial_location": [0, 10], "speed": 1.0, "free_time": 0},
        {"id": 1, "type": "1", "initial_location": [-10, 10], "speed": 1.0, "free_time": 0},
        {"id": 2, "type": "1", "initial_location": [-20, 10], "speed": 1.0, "free_time": 0},
        {"id": 3, "type": "1", "initial_location": [-30, 10], "speed": 1.0, "free_time": 0},
        {"id": 4, "type": "1", "initial_location": [-40, 10], "speed": 1.0, "free_time": 0},
        {"id": 5, "type": "1", "initial_location": [-50, 10], "speed": 1.0, "free_time": 0},
        {"id": 6, "type": "1", "initial_location": [-60, 10], "speed": 1.0, "free_time": 0},
        {"id": 7, "type": "1", "initial_location": [-70, 10], "speed": 1.0, "free_time": 0},
        {"id": 8, "type": "1", "initial_location": [-80, 10], "speed": 1.0, "free_time": 0},
        {"id": 9, "type": "1", "initial_location": [-90, 10], "speed": 1.0, "free_time": 0}
    ],
    "meta_tasks": [
        {"id": 0, "location": [10, 10], "required_robot_type": "1", "action": "action1", "duration": 2, "belong_to": 0},
        {"id": 1, "location": [10, 10], "required_robot_type": "1", "action": "action2", "duration": 2, "belong_to": 0},
        {"id": 2, "location": [10, 10], "required_robot_type": "1", "action": "action3", "duration": 2, "belong_to": 0},
        {"id": 3, "location": [10, 10], "required_robot_type": "1", "action": "action4", "duration": 2, "belong_to": 0},
        {"id": 4, "location": [10, 10], "required_robot_type": "1", "action": "action5", "duration": 2, "belong_to": 0},
        {"id": 5, "location": [10, 10], "required_robot_type": "1", "action": "action6", "duration": 2, "belong_to": 0},
        {"id": 6, "location": [10, 10], "required_robot_type": "1", "action": "action7", "duration": 2, "belong_to": 0},
        {"id": 7, "location": [10, 10], "required_robot_type": "1", "action": "action8", "duration": 2, "belong_to": 0},
        {"id": 8, "location": [10, 10], "required_robot_type": "1", "action": "action9", "duration": 2, "belong_to": 0},
        {"id": 9, "location": [10, 10], "required_robot_type": "1", "action": "action10", "duration": 2, "belong_to": 0},
        {"id": 10, "location": [10, 10], "required_robot_type": "1", "action": "action11", "duration": 2, "belong_to": 0},
        {"id": 11, "location": [10, 10], "required_robot_type": "1", "action": "action12", "duration": 2, "belong_to": 0},
        {"id": 12, "location": [10, 10], "required_robot_type": "1", "action": "action13", "duration": 2, "belong_to": 0},
        {"id": 13, "location": [10, 10], "required_robot_type": "1", "action": "action14", "duration": 2, "belong_to": 0},
        {"id": 14, "location": [10, 10], "required_robot_type": "1", "action": "action15", "duration": 2, "belong_to": 0},
        {"id": 15, "location": [10, 10], "required_robot_type": "1", "action": "action16", "duration": 2, "belong_to": 0},
        {"id": 16, "location": [10, 10], "required_robot_type": "1", "action": "action17", "duration": 2, "belong_to": 0},
        {"id": 17, "location": [10, 10], "required_robot_type": "1", "action": "action18", "duration": 2, "belong_to": 0},
        {"id": 18, "location": [10, 10], "required_robot_type": "1", "action": "action19", "duration": 2, "belong_to": 0},
        {"id": 19, "location": [10, 10], "required_robot_type": "1", "action": "action20", "duration": 2, "belong_to": 0}
    ],
    "task_dependencies": [[1, 0]],
    "task_simultaneity": [[1, 2]],
    "task_consistency": [[3, 4]],
    "task_exclusivity": [[0, 5]]
}
"""


class TestNode:
    def __init__(self):
        self.client = rospy.ServiceProxy("/task_alloc_service", TaskAllocSrv)
        self.client.wait_for_service()
        resp = self.client.call(SIMPLE_EXAMPLE_PROBLEM)
        solution = json_lib.loads(resp.ta_solution_json)
        pprint.pprint(solution)


if __name__ == "__main__":
    rospy.init_node("test_node")
    TestNode()
    rospy.spin()

SIMPLE_EXAMPLE_SOLUTION = """
{"robot_schedule": {"1": [{"action": "action2",
                            "belong_to": 0,
                            "duration": 2,
                            "id": 1,
                            "location": [10, 10],
                            "required_robot_type": "1"},
                            {"action": "action4",
                            "belong_to": 0,
                            "duration": 2,
                            "id": 3,
                            "location": [10, 10],
                            "required_robot_type": "1"},
                            {"action": "action5",
                            "belong_to": 0,
                            "duration": 2,
                            "id": 4,
                            "location": [10, 10],
                            "required_robot_type": "1"}],
                    "2": [{"action": "action1",
                            "belong_to": 0,
                            "duration": 2,
                            "id": 0,
                            "location": [10, 10],
                            "required_robot_type": "1"},
                            {"action": "action3",
                            "belong_to": 0,
                            "duration": 2,
                            "id": 2,
                            "location": [10, 10],
                            "required_robot_type": "1"}],
                    "3": [{"action": "action6",
                            "belong_to": 0,
                            "duration": 2,
                            "id": 5,
                            "location": [10, 10],
                            "required_robot_type": "1"}]},
 "task_dependencies": [[1, 0]],
 "task_simultaneity": [[1, 2]],
 "T_max": 8.019999999999714}
"""
