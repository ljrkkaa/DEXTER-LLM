from __future__ import annotations

from .spec_types import RewardResult, TranslationResult, ValidationResult


def _planner_quality_reward(solver_result) -> tuple[float, float]:
    if not solver_result or not solver_result.get("feasible", False):
        return -1.0, 0.0

    cost = solver_result.get("best_cost")
    horizon = solver_result.get("horizon")
    quality_reward = 0.0
    if isinstance(cost, (int, float)):
        quality_reward -= min(float(cost) / 100.0, 2.0)
    if isinstance(horizon, (int, float)):
        quality_reward -= min(float(horizon) / 100.0, 1.0)
    return 5.0, quality_reward


def score_candidate(
    translation: TranslationResult,
    validation: ValidationResult,
    solver_result=None,
) -> RewardResult:
    format_reward = 0.5 if translation.normalized_formula else -2.0
    syntax_reward = 1.5 if validation.syntax_ok else -4.0
    ap_reward = 1.0 if validation.ap_ok else -3.0
    planner_reward, quality_reward = _planner_quality_reward(solver_result)

    if not validation.ltl2ba_ok:
        planner_reward = min(planner_reward, -1.0)
        quality_reward = 0.0

    total_reward = (
        format_reward
        + syntax_reward
        + ap_reward
        + planner_reward
        + quality_reward
    )
    return RewardResult(
        format_reward=format_reward,
        syntax_reward=syntax_reward,
        ap_reward=ap_reward,
        planner_reward=planner_reward,
        quality_reward=quality_reward,
        total_reward=total_reward,
        metadata={"error_code": validation.error_code},
    )
