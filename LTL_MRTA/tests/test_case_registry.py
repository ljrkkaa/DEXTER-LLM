import unittest

from mrta.nl2ltl.case_registry import build_default_case_registry


class CaseRegistryTests(unittest.TestCase):
    def test_registry_contains_all_primary_cases(self) -> None:
        registry = build_default_case_registry()

        self.assertEqual(sorted(registry.keys()), list(range(1, 11)))

    def test_case_nine_renders_formula_from_robot_count(self) -> None:
        registry = build_default_case_registry()

        case_spec = registry[9]
        rendered = case_spec.render_formula(robot_count=8)

        self.assertIn("l2_1_8_0", rendered)
        self.assertIn("l3_1_4_0", rendered)
        self.assertIn("l4_1_4_0", rendered)


if __name__ == "__main__":
    unittest.main()
