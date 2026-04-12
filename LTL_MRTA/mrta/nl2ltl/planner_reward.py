from __future__ import annotations

from .rewards import score_candidate
from .spec_types import TranslationResult, ValidationResult
from .validator import FormulaValidator


def score_formula_with_planner(
    formula: str,
    workspace_name: str,
    *,
    robot_count: int | None = None,
    solver,
):
    validator = FormulaValidator(workspace_name=workspace_name)
    validation = validator.validate(formula)
    solver_result = None
    if validation.syntax_ok and validation.ap_ok and validation.ltl2ba_ok:
        solver_result = solver(
            formula,
            workspace_name,
            robot_count=robot_count,
        )
    return score_candidate(
        TranslationResult(raw_generation=formula, normalized_formula=formula),
        validation,
        solver_result=solver_result,
    )
