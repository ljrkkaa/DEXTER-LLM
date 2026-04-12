from __future__ import annotations

import os
import re
import subprocess
from typing import List

from .ap_schema import parse_ap
from .normalizer import normalize_formula
from .spec_types import ValidationResult
from .vocabulary import get_workspace_regions, resolve_region_alias


AP_TOKEN_PATTERN = re.compile(r"\b[A-Za-z]\d+_\d+_\d+_\d+\b")


class FormulaValidator:
    def __init__(self, workspace_name: str) -> None:
        self.workspace_name = workspace_name
        self.allowed_regions = get_workspace_regions(workspace_name)
        self.ltl2ba_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)), "..", "ltl2ba"
        )
        self.ltl2ba_path = os.path.abspath(self.ltl2ba_path)

    def validate(self, formula: str) -> ValidationResult:
        normalized = normalize_formula(formula)
        if not normalized:
            return ValidationResult(
                formula=formula,
                normalized_formula=normalized,
                syntax_ok=False,
                ap_ok=False,
                ltl2ba_ok=False,
                error_code="empty_formula",
                error_message="Formula is empty after normalization.",
            )

        ap_tokens = AP_TOKEN_PATTERN.findall(normalized)
        unknown_tokens: List[str] = []
        for token in ap_tokens:
            atom = parse_ap(token)
            resolved_region = resolve_region_alias(self.workspace_name, atom.region)
            if resolved_region not in self.allowed_regions:
                unknown_tokens.append(token)

        if unknown_tokens:
            return ValidationResult(
                formula=formula,
                normalized_formula=normalized,
                syntax_ok=True,
                ap_ok=False,
                ltl2ba_ok=False,
                ap_tokens=ap_tokens,
                unknown_tokens=unknown_tokens,
                error_code="unknown_ap",
                error_message="Formula contains APs outside the current workspace.",
            )

        try:
            subprocess.run(
                [self.ltl2ba_path, "-f", normalized],
                check=True,
                capture_output=True,
                text=True,
            )
        except subprocess.CalledProcessError as exc:
            return ValidationResult(
                formula=formula,
                normalized_formula=normalized,
                syntax_ok=False,
                ap_ok=True,
                ltl2ba_ok=False,
                ap_tokens=ap_tokens,
                error_code="ltl2ba_error",
                error_message=exc.stderr.strip() or exc.stdout.strip(),
            )

        return ValidationResult(
            formula=formula,
            normalized_formula=normalized,
            syntax_ok=True,
            ap_ok=True,
            ltl2ba_ok=True,
            ap_tokens=ap_tokens,
        )
