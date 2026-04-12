import unittest

from mrta.nl2ltl.ap_schema import APAtom, format_ap, parse_ap


class APParseTests(unittest.TestCase):
    def test_parse_structured_ap(self) -> None:
        atom = parse_ap("l4_2_3_1")

        self.assertEqual(
            atom,
            APAtom(region="l4", robot_type=2, robot_count=3, same_robot_group=1),
        )

    def test_format_round_trip(self) -> None:
        atom = APAtom(region="l3", robot_type=1, robot_count=2, same_robot_group=0)

        self.assertEqual(format_ap(atom), "l3_1_2_0")


if __name__ == "__main__":
    unittest.main()
