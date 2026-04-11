# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

DEXTER-LLM is a ROS Noetic framework for dynamic long-term task planning in heterogeneous multi-robot systems using Large Language Models. It integrates LLMs for real-time task decomposition with MILP optimization for task allocation and scheduling.

## Build System

This is a ROS Noetic catkin workspace. Build commands:

```bash
# Build all packages
catkin_make

# Source the workspace (required before running any ROS commands)
source devel/setup.bash
```

**Dependencies:**
- ROS Noetic
- Gurobi 11.0.3 (for MILP solver)
- Python 3.8 packages: `rospy`, `openai`, `cvxpy`, `numpy`
- System: `ros-noetic-jsk-rviz-plugins`, `libarmadillo-dev`

## Running the System

The system requires running 4 separate terminals in order:

**Chemical Plant Simulation:**
```bash
source devel/setup.bash && roslaunch test rviz.launch
source devel/setup.bash && roslaunch test map.launch
source devel/setup.bash && roslaunch test sim.launch
source devel/setup.bash && roslaunch test test.launch
```

**Arctic Region Simulation:**
```bash
source devel/setup.bash && roslaunch test rviz.launch
source devel/setup.bash && roslaunch test map_ice.launch
source devel/setup.bash && roslaunch test sim_ice.launch
source devel/setup.bash && roslaunch test test_ice.launch
```

**Important:** Wait for the map to display in RViz after running `map.launch` before starting `sim.launch`.

## Architecture Overview

The system follows a service-oriented architecture with ROS nodes communicating via topics and services:

### Core Packages

**task_gen_llm** ([`src/task_gen_llm/`](src/task_gen_llm/))
- `task_gen_manager.py` - ROS service node for LLM-based task decomposition
- `task_gen_client.py` - Client wrapper for OpenAI API calls
- Provides `/gen_tasks` service ([`TaskGenSrv.srv`](src/task_gen_llm/srv/TaskGenSrv.srv))
- Supports three modes: `auto` (LLM API), `manual` (human-in-the-loop), `preset` (ground truth)
- Prompt templates in [`prompt_templates/`](src/task_gen_llm/prompt_templates/)

**task_alloc_milp** ([`src/task_alloc_milp/`](src/task_alloc_milp/))
- `task_alloc_ros.py` - ROS service node for MILP optimization
- `task_alloc_solver.py` - CVXPY-based MILP solver for task allocation
- Provides `/task_alloc_service` service ([`TaskAllocSrv.srv`](src/task_alloc_milp/srv/TaskAllocSrv.srv))
- Optimizes for makespan considering robot capabilities, dependencies, simultaneity, and exclusivity constraints

**test** ([`src/test/`](src/test/))
- `task_manager.py` - Main orchestration node; coordinates task generation, allocation, and execution
- `task_database.py` - In-memory database for tasks, robots, objects, and world state
- Launch files for Factory and Arctic simulations
- Configuration files in [`config/`](src/test/config/) and [`files/`](src/test/files/)

**simple_world_sim** ([`src/simple_world_sim/`](src/simple_world_sim/))
- `world_manager.py` - Simulates world objects and robot interactions
- `world_classes.py` - Object and robot class definitions
- `marker_factory.py` - RViz visualization markers

**gantt_ros** ([`src/gantt_ros/`](src/gantt_ros/))
- `gantt.py` - Generates Gantt charts for task schedule visualization

**ego_planner** ([`src/ego_planner/`](src/ego_planner/))
- External UAV trajectory planner (git submodule)
- Provides `run_in_sim.launch` for launching drone instances

### Key ROS Services

| Service | Package | Purpose |
|---------|---------|---------|
| `/gen_tasks` | task_gen_llm | Decomposes high-level tasks into subtasks using LLM |
| `/task_alloc_service` | task_alloc_milp | Optimally assigns subtasks to robots |
| `/alloc_tasks` | task_alloc_milp | Alias used by task_manager |

### Key ROS Topics

| Topic | Direction | Purpose |
|-------|-----------|---------|
| `/assign_tasks` | Publish | Assigns tasks to robots |
| `/robot_state` | Subscribe | Receives robot state updates |
| `/script` | Subscribe | Receives scenario script commands |
| `/extended_vis` | Publish | Visualization markers |

### Data Flow

1. **Task Input:** High-level tasks arrive via `/script` topic (e.g., "task: extinguish {flame}: {flame}=1,2,3")
2. **Task Generation:** `task_manager` calls `/gen_tasks` service → LLM decomposes into subtask sequences
3. **Task Allocation:** For each candidate sequence, `task_manager` calls `/task_alloc_service` → MILP solver computes optimal assignment
4. **Execution:** Best assignment is published on `/assign_tasks` for robot execution
5. **Replanning:** New resources or high-priority tasks trigger re-allocation of pending tasks

### LLM Configuration

Configure LLM endpoint in [`src/task_gen_llm/scripts/task_gen_client.py`](src/task_gen_llm/scripts/task_gen_client.py):
- `BASE_URL` - API endpoint (default: DeepSeek)
- `MODEL` - Model name
- `API_KEY` - Authentication key

Set `mode` to `auto` in [`src/test/launch/test.launch`](src/test/launch/test.launch) for real LLM calls; `preset` mode uses ground truth responses for testing without LLM configuration.

### Simulation Scenarios

**Factory Scenario:** Fire rescue in chemical plant with:
- Objects: {flame}, {injured_person}, {rescue_station}, {water_source}, {sand_heap}, {fire_extinguisher}
- Robot types: operating_drone, transporting_cart, fire_extinguishing_cart

**Arctic Scenario:** Arctic exploration with:
- Objects: {algae}, {injured_animal}, {rescue_station}, {snow_heap}, {expedition_base}

### Script Format

Task scripts use format: `<type>: <description>: <remaps>`
- Task: `task: extinguish {flame}: {flame}=1,2,3`
- Priority task: `task-p5: rescue {injured_person}: {injured_person}=1`
- Resource: `resource: We detected a {rescue_station}: {rescue_station}=5,5,5`
