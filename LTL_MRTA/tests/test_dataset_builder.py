import unittest

from mrta.nl2ltl.dataset_builder import build_case_records


class DatasetBuilderTests(unittest.TestCase):
    def test_build_case_records_contains_instruction_and_output(self) -> None:
        records = build_case_records(case_ids=[1, 9], robot_count=8)

        self.assertEqual(len(records), 2)
        self.assertIn("instruction", records[0])
        self.assertIn("input", records[0])
        self.assertIn("output", records[0])
        self.assertIn("l2_1_8_0", records[1]["output"])


if __name__ == "__main__":
    unittest.main()
