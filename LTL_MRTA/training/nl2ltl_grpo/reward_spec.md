# Reward Specification

The reward function is intentionally rule-based.

Main components:
- `format_reward`: final formula extracted successfully
- `syntax_reward`: normalized formula passes the `ltl2ba` parser
- `ap_reward`: all APs belong to the active workspace
- `planner_reward`: full planner finds a feasible solution
- `quality_reward`: lower cost and shorter horizon get slightly higher reward

Priority order:
1. Feasible planner result
2. Buchi / parser success
3. AP legality
4. Quality shaping

This prevents the model from chasing small path-cost gains while still producing invalid formulas.
