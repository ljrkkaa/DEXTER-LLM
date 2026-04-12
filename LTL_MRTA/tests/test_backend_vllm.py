import unittest

from mrta.nl2ltl.backend_vllm import build_messages, extract_prediction_text


class BackendVLLMTests(unittest.TestCase):
    def test_build_messages_keeps_instruction_and_input(self) -> None:
        messages = build_messages(
            system_prompt="system",
            instruction="translate",
            input_text="visit l2 then l3",
        )

        self.assertEqual(messages[0]["role"], "system")
        self.assertIn("translate", messages[1]["content"])
        self.assertIn("visit l2 then l3", messages[1]["content"])

    def test_extract_prediction_text_strips_think_block(self) -> None:
        text = "<think>\nreasoning\n</think>\nfinally l2_1_1_0"

        self.assertEqual(extract_prediction_text(text), "finally l2_1_1_0")


if __name__ == "__main__":
    unittest.main()
