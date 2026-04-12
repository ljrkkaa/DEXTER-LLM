from __future__ import annotations

from dataclasses import dataclass

from .case_registry import build_default_case_registry
from .prompts import build_instruction
from .spec_types import PipelineResult
from .validator import FormulaValidator


@dataclass(frozen=True)
class PipelineConfig:
    workspace_name: str | None = None
    instruction: str = build_instruction()


class NL2LTLPipeline:
    def __init__(self, translator, solver=None, config: PipelineConfig | None = None) -> None:
        self.translator = translator
        self.solver = solver
        self.config = config or PipelineConfig()
        self.registry = build_default_case_registry()

    def run(
        self,
        *,
        case_id: int | None = None,
        task_text: str | None = None,
        formula: str | None = None,
        robot_count: int | None = None,
    ) -> PipelineResult:
        if formula:
            active_text = task_text or formula
            translation = self.translator.translate(active_text, self.config.instruction)
            translation = type(translation)(
                raw_generation=translation.raw_generation,
                normalized_formula=formula,
                thinking=translation.thinking,
                metadata=translation.metadata,
            )
            workspace_name = self.config.workspace_name or "case1"
            effective_robot_count = robot_count
        elif case_id is not None:
            spec = self.registry[case_id]
            active_text = task_text or spec.english_task
            translation = self.translator.translate(active_text, self.config.instruction)
            workspace_name = spec.workspace_name
            effective_robot_count = robot_count or spec.default_robot_count
        elif task_text:
            active_text = task_text
            translation = self.translator.translate(active_text, self.config.instruction)
            workspace_name = self.config.workspace_name or "case1"
            effective_robot_count = robot_count
        else:
            raise ValueError("One of case_id, task_text, or formula must be provided.")

        validator = FormulaValidator(workspace_name=workspace_name)
        validation = validator.validate(translation.normalized_formula)
        solver_result = None
        if self.solver is not None and validation.syntax_ok and validation.ap_ok and validation.ltl2ba_ok:
            solver_result = self.solver(
                translation.normalized_formula,
                workspace_name,
                robot_count=effective_robot_count,
            )
        return PipelineResult(
            task_text=active_text,
            translation=translation,
            validation=validation,
            solver_result=solver_result,
        )
