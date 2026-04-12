from __future__ import annotations

import re


TEXTUAL_OPERATOR_MAP = {
    "globally": "[]",
    "finally": "<>",
    "next": "X",
    "until": "U",
    "implies": "->",
    "and": "&&",
    "or": "||",
    "not": "!",
}


def strip_thinking(raw_text: str) -> str:
    text = raw_text.strip()
    if "</think>" not in text:
        return text

    after_think = text.split("</think>")[-1].strip()
    lines = [line.strip() for line in after_think.splitlines() if line.strip()]
    return lines[-1] if lines else after_think


def normalize_formula(raw_text: str) -> str:
    normalized = strip_thinking(raw_text)

    for textual, symbolic in TEXTUAL_OPERATOR_MAP.items():
        normalized = re.sub(
            rf"\b{textual}\b",
            f" {symbolic} ",
            normalized,
            flags=re.IGNORECASE,
        )

    normalized = re.sub(r"\s+", " ", normalized).strip()
    normalized = normalized.replace("( ", "(").replace(" )", ")")
    return normalized
