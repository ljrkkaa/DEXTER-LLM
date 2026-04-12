import unittest

from mrta.task import Task
from mrta.nl2ltl.validator import FormulaValidator
from mrta.nl2ltl.vocabulary import resolve_region_alias


class TaskAndValidatorTests(unittest.TestCase):
    def test_task_accepts_explicit_formula(self) -> None:
        task = Task(formula="<> l2_1_1_0")

        self.assertEqual(task.formula, "<> l2_1_1_0")

    def test_alias_resolution_for_case3_workspace(self) -> None:
        self.assertEqual(resolve_region_alias("case3", "b1"), "l2")
        self.assertEqual(resolve_region_alias("case3", "l4"), "l4")

    def test_validator_accepts_known_formula(self) -> None:
        validator = FormulaValidator(workspace_name="case1")

        result = validator.validate("<> l2_1_1_0 && [] ! l4_1_2")

        self.assertTrue(result.syntax_ok)
        self.assertTrue(result.ap_ok)
        self.assertTrue(result.ltl2ba_ok)


if __name__ == "__main__":
    unittest.main()
