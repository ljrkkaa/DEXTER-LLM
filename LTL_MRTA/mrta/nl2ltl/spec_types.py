from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass(frozen=True)
class ValidationResult:
    formula: str
    normalized_formula: str
    syntax_ok: bool
    ap_ok: bool
    ltl2ba_ok: bool
    ap_tokens: List[str] = field(default_factory=list)
    unknown_tokens: List[str] = field(default_factory=list)
    error_code: str = ""
    error_message: str = ""
    metadata: Dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class TranslationResult:
    raw_generation: str
    normalized_formula: str
    thinking: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class PipelineResult:
    task_text: str
    translation: TranslationResult
    validation: ValidationResult
    solver_result: Any | None = None


@dataclass(frozen=True)
class RewardResult:
    format_reward: float
    syntax_reward: float
    ap_reward: float
    planner_reward: float
    quality_reward: float
    total_reward: float
    metadata: Dict[str, Any] = field(default_factory=dict)
