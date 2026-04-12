from __future__ import annotations

from typing import Iterable


def build_instruction() -> str:
    return (
        "Translate the following MRTA task description into a single LTL formula "
        "for the LTL_MRTA project."
    )


def build_system_prompt(workspace_name: str, allowed_regions: Iterable[str]) -> str:
    regions = ", ".join(allowed_regions)
    return (
        "You are an expert in translating controlled natural language into Linear "
        "Temporal Logic (LTL) for the LTL_MRTA project.\n"
        f"Current workspace: {workspace_name}.\n"
        f"Allowed region propositions in this workspace: {regions}.\n"
        "Rules:\n"
        "1. Think inside <think>...</think> if needed.\n"
        "2. After </think>, output exactly one LTL formula.\n"
        "3. Use only project-supported operators and proposition names.\n"
        "4. Do not add explanations after the formula."
    )
