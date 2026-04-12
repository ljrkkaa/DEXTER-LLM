import unittest

from mrta.nl2ltl.normalizer import normalize_formula, strip_thinking


class NormalizerTests(unittest.TestCase):
    def test_strip_thinking_keeps_last_formula_line(self) -> None:
        raw = "<think>\nreasoning\n</think>\nfinally a and b"

        self.assertEqual(strip_thinking(raw), "finally a and b")

    def test_normalize_textual_operators(self) -> None:
        raw = "globally finally l2_1_1_1 and not l4_1_2"

        self.assertEqual(normalize_formula(raw), "[] <> l2_1_1_1 && ! l4_1_2")


if __name__ == "__main__":
    unittest.main()
