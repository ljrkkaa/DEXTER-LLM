from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List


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
