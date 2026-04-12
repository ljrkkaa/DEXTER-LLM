import json
import tempfile
import unittest
from pathlib import Path

from mrta.nl2ltl.logging_utils import append_jsonl
from mrta.nl2ltl.runtime import NL2LTLPipeline, PipelineConfig
from mrta.nl2ltl.spec_types import TranslationResult


class _StubTranslator:
    def __init__(self, formula: str) -> None:
        self.formula = formula

    def translate(self, task_text: str, instruction: str) -> TranslationResult:
        return TranslationResult(
            raw_generation=f"<think>stub</think>\n{self.formula}",
            normalized_formula=self.formula,
            thinking="stub",
        )


class _StubSolver:
    def __call__(self, formula: str, workspace_name: str, robot_count=None, **kwargs):
        return {
            "formula": formula,
            "workspace_name": workspace_name,
            "robot_count": robot_count,
            "feasible": True,
        }


class RuntimeAndLoggingTests(unittest.TestCase):
    def test_pipeline_uses_case_registry_to_translate(self) -> None:
        pipeline = NL2LTLPipeline(
            translator=_StubTranslator("<> l2_1_1_0"),
            config=PipelineConfig(workspace_name="case1"),
        )

        result = pipeline.run(case_id=2)

        self.assertEqual(result.translation.normalized_formula, "<> l2_1_1_0")
        self.assertIn("Infinitely often", result.task_text)
        self.assertTrue(result.validation.syntax_ok)

    def test_append_jsonl_writes_single_line(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            output_path = Path(tmp_dir) / "events.jsonl"
            append_jsonl(output_path, {"event": "ok", "count": 1})

            payload = output_path.read_text(encoding="utf-8").strip()
            self.assertEqual(json.loads(payload), {"event": "ok", "count": 1})

    def test_pipeline_can_invoke_solver_on_valid_formula(self) -> None:
        pipeline = NL2LTLPipeline(
            translator=_StubTranslator("<> l2_1_1_0"),
            solver=_StubSolver(),
            config=PipelineConfig(workspace_name="case1"),
        )

        result = pipeline.run(task_text="visit l2")

        self.assertEqual(result.solver_result["formula"], "<> l2_1_1_0")
        self.assertTrue(result.solver_result["feasible"])


if __name__ == "__main__":
    unittest.main()
