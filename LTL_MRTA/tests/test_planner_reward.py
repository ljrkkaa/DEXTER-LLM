import unittest

from mrta.nl2ltl.planner_reward import score_formula_with_planner


class PlannerRewardTests(unittest.TestCase):
    def test_score_formula_with_planner_uses_solver(self) -> None:
        calls = []

        def solver(formula: str, workspace_name: str, robot_count=None, **kwargs):
            calls.append((formula, workspace_name, robot_count))
            return {"feasible": True, "best_cost": 5.0, "horizon": 8}

        reward = score_formula_with_planner(
            formula="<> l2_1_1_0",
            workspace_name="case1",
            solver=solver,
        )

        self.assertEqual(calls[0][0], "<> l2_1_1_0")
        self.assertGreater(reward.total_reward, 0)


if __name__ == "__main__":
    unittest.main()
