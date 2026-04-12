import unittest

from mrta.nl2ltl.prompts import build_instruction, build_system_prompt


class PromptTests(unittest.TestCase):
    def test_system_prompt_mentions_project_constraints(self) -> None:
        prompt = build_system_prompt("case3", ["l1", "l2", "l3"])

        self.assertIn("LTL_MRTA", prompt)
        self.assertIn("case3", prompt)
        self.assertIn("l1, l2, l3", prompt)

    def test_instruction_is_project_specific(self) -> None:
        instruction = build_instruction()

        self.assertIn("MRTA", instruction)
        self.assertIn("LTL", instruction)


if __name__ == "__main__":
    unittest.main()
