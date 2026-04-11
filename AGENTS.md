# Repository Guidelines

## Project Structure & Module Organization
This repository is a ROS Noetic catkin workspace. Core packages live in `src/`: `task_gen_llm` for LLM task decomposition, `task_alloc_milp` for CVXPY/Gurobi allocation, `test` for orchestration and launch files, `simple_world_sim` for world simulation, and `gantt_ros` for schedule visualization. `src/ego_planner` is an external planner subtree; treat it as vendor code unless a task explicitly targets it. `LTL_MRTA/` is a separate Python package for temporal-logic experiments. Documentation and site assets live in `docs/`, while `scripts/` contains standalone checks such as `milp_test.py`. `build/` and `devel/` are generated catkin outputs.

## Build, Test, and Development Commands
Run `catkin_make` from the repository root to build all ROS packages. After every build, source the workspace with `source devel/setup.bash` before using ROS commands. Common local runs:

```bash
roslaunch test rviz.launch
roslaunch test map.launch
roslaunch test sim.launch
roslaunch test test.launch
```

Use `python3 scripts/milp_test.py` to verify the local CVXPY and Gurobi setup. For the auxiliary planner package, use `cd LTL_MRTA && conda env create -f environment.yml` or `pip install -e .`.

## Coding Style & Naming Conventions
Follow existing ROS Python style: 4-space indentation, `snake_case` for functions, variables, scripts, topics, and parameters, and `PascalCase` for classes such as `TaskGenManager`. Keep ROS package and launch file names lowercase with underscores. No repo-wide formatter or linter is configured, so keep diffs minimal and match the surrounding file’s import order, comments, and docstring style.

## Testing Guidelines
Tests are mostly ROS smoke tests and solver checks rather than a single unified suite. Keep new tests near the package they cover, typically under `src/<package>/test/` with names like `test_node.py`. Validate service changes by launching the target node first, then running the matching test node, for example `python3 src/task_gen_llm/test/test_node.py`. There is no enforced coverage threshold; PRs should state what scenario, launch file, or service path was exercised.

## Commit & Pull Request Guidelines
Recent history uses short, imperative subjects such as `update readme` and `add submodules`. Prefer the same style, ideally with a scope: `update task alloc logging`. PRs should include a concise description, linked issue or task, exact validation commands, and screenshots when changing RViz output, docs pages, or other visuals.

## Configuration Tips
LLM credentials are configured in `src/task_gen_llm/scripts/task_gen_client.py`; do not commit real API keys. Large `.dae` assets under `src/test/files/` are downloaded separately, so document any new external asset source in `README.md`.
