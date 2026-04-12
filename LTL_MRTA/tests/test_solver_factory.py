import unittest

from mrta.solver import build_workspace


class SolverFactoryTests(unittest.TestCase):
    def test_build_case1_workspace(self) -> None:
        workspace = build_workspace("case1")

        self.assertEqual(workspace.type_num, {1: 3, 2: 2})

    def test_build_case3_workspace_uses_robot_count(self) -> None:
        workspace = build_workspace("case3", robot_count=6)

        self.assertEqual(workspace.type_num, {1: 6})


if __name__ == "__main__":
    unittest.main()
