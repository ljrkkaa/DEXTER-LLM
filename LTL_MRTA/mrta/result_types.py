from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict


@dataclass
class SolveResult:
    formula: str
    workspace_name: str
    feasible: bool
    best_cost: float | None = None
    runtime_seconds: float | None = None
    horizon: int | None = None
    mode: str | None = None
    path_count: int = 0
    error_message: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
