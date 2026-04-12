import unittest

from mrta.nl2ltl.rewards import score_candidate
from mrta.nl2ltl.spec_types import TranslationResult, ValidationResult


class RewardTests(unittest.TestCase):
    def test_invalid_formula_receives_negative_reward(self) -> None:
        reward = score_candidate(
            TranslationResult(raw_generation="", normalized_formula=""),
            ValidationResult(
                formula="",
                normalized_formula="",
                syntax_ok=False,
                ap_ok=False,
                ltl2ba_ok=False,
                error_code="empty_formula",
            ),
        )

        self.assertLess(reward.total_reward, 0)

    def test_feasible_solver_result_receives_positive_reward(self) -> None:
        reward = score_candidate(
            TranslationResult(raw_generation="", normalized_formula="<> l2_1_1_0"),
            ValidationResult(
                formula="<> l2_1_1_0",
                normalized_formula="<> l2_1_1_0",
                syntax_ok=True,
                ap_ok=True,
                ltl2ba_ok=True,
            ),
            solver_result={"feasible": True, "best_cost": 10.0, "horizon": 12},
        )

        self.assertGreater(reward.total_reward, 0)
        self.assertGreater(reward.planner_reward, 0)


if __name__ == "__main__":
    unittest.main()
