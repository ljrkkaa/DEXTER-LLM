# Task Allocation MILP 🤖

This repository uses Mixed-Integer Linear Programming (MILP) optimization algorithm to solve task allocation problems and is implemented as a ROS package.

## 📚 Table of Contents
- [Task Allocation MILP 🤖](#task-allocation-milp-)
	- [📚 Table of Contents](#-table-of-contents)
	- [📝 Introduction](#-introduction)
	- [📖 Mathematical Model](#-mathematical-model)
	- [⬇️ Installation](#️-installation)
	- [⛽ Dependencies](#-dependencies)
	- [🚀 Test](#-test)
	- [🧭 Input and Output Format](#-input-and-output-format)

## 📝 Introduction
This project aims to solve task allocation problems using the MILP optimization algorithm. It can run in a ROS environment and provides flexible interfaces for easy integration into other systems.

## 📖 Mathematical Model

The task allocation problem is formulated as a **Mixed-Integer Linear Programming (MILP)** model.

### **Parameters**
- $a_{ij}$: Robot $i$ is able to execute task $j$
- $A$: Set of tuples $(j, k)$ where tasks $j$ and $k$ must be executed simultaneously
- $S$: Set of tuples $(j, k)$ where tasks $j$ and $k$ must be executed by the same robot
- $D$: Set of tuples $(j, k)$ where tasks $j$ and $k$ must be executed by different robots
- $d_{ij}$: Travel time from the initial position of robot $i$ to task $j$
- $d_{jk}$: Travel time from task $j$ to task $k$
- $e_j$: Execution time of task $j$
- $\text{prec}(j)$: Set of precedent tasks for task $j$

### **Variables**
- $x_{ij} \in \{0,1\}$: Robot $i$ executes task $j$
- $y_{jk} \in \{0,1\}$: Task $k$ is adjacent to task $j$ ($j \to k$)
- $z_{jk} \in \{0,1\}$: Task $j$ is executed earlier than task $k$
- $t_j$: Start time of task $j$
- $T_{\max}$: The maximum finish time of all tasks

### **Objective Function and Constraints**

![Mathematical Model](images/Mathematical%20Model.jpg)

This formulation ensures that each task is assigned to exactly one robot while respecting time dependencies, adjacency constraints, and precedence relationships. The goal is to minimize the overall makespan $( T_{\max} )$.

## ⬇️ Installation
This repo is a ROS package, so you can directly clone it to your own workspace. While the **recommended** usage is adding it as a git submodule, which can keep up with the newest version.

1. Create your workspace:
    ```bash
	mkdir -p your_ws/src
	cd your_ws
	catkin_make
	git init
	```
2. Add this repository as submodule:
	```bash
	git submodule add https://github.com/TCXM/task_alloc_milp.git src/task_alloc_milp
	```

## ⛽ Dependencies

You need to have:

1. Solver: Gurobi
2. Python package: cvxpy, numpy, gurobipy
3. ROS: Noetic

## 🚀 Test
After constructing your environment, you can build and test this package:
```bash
catkin_make
source ./devel/setup.bash
roslaunch task_alloc_milp test.launch
```

## 🧭 Input and Output Format

### Input Format:
```json
{
    "robots": [
        {"id": 0, "type": "1", "initial_location": [0, 10], "speed": 1.0},
        {"id": 1, "type": "1", "initial_location": [-10, 10], "speed": 1.0},
        {"id": 2, "type": "1", "initial_location": [-20, 10], "speed": 1.0}
    ],
    "meta_tasks": [
        {"id": 0, "location": [10, 10], "required_robot_type": "1", "action": "action1", "duration": 2},
        {"id": 1, "location": [10, 10], "required_robot_type": "1", "action": "action2", "duration": 2},
        {"id": 2, "location": [10, 10], "required_robot_type": "1", "action": "action3", "duration": 2},
        {"id": 3, "location": [10, 10], "required_robot_type": "1", "action": "action4", "duration": 2},
        {"id": 4, "location": [10, 10], "required_robot_type": "1", "action": "action5", "duration": 2},
        {"id": 5, "location": [10, 10], "required_robot_type": "1", "action": "action6", "duration": 2}
    ],
    "task_dependencies": [[1, 0]],
    "task_simultaneity": [[1, 2]],
    "task_consistency": [[3, 4]],
    "task_exclusivity": [[0, 5]]
}
```
### Output Format:
```json
{
    "robot_schedule": {
        "1": [ {"action": "action2",
                "duration": 2,
                "id": 1,
                "location": [10, 10],
                "required_robot_type": "1"},
               {"action": "action4",
                "duration": 2,
                "id": 3,
                "location": [10, 10],
                "required_robot_type": "1"},
               {"action": "action5",
                "duration": 2,
                "id": 4,
                "location": [10, 10],
                "required_robot_type": "1"}],
        "2": [ {"action": "action1",
                "duration": 2,
                "id": 0,
                "location": [10, 10],
                "required_robot_type": "1"},
               {"action": "action3",
                "duration": 2,
                "id": 2,
                "location": [10, 10],
                "required_robot_type": "1"}],
        "3": [ {"action": "action6",
                "duration": 2,
                "id": 5,
                "location": [10, 10],
                "required_robot_type": "1"}]
    },
    "task_dependencies": [[1, 0]],
    "task_simultaneity": [[1, 2]]
}
```