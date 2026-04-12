from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable, List

from .case_registry import build_default_case_registry
from .prompts import build_instruction


def build_case_records(
    case_ids: Iterable[int] | None = None, robot_count: int | None = None
) -> List[dict]:
    registry = build_default_case_registry()
    selected_case_ids = list(case_ids) if case_ids is not None else sorted(registry.keys())
    instruction = build_instruction()
    records: List[dict] = []
    for case_id in selected_case_ids:
        spec = registry[case_id]
        records.append(
            {
                "id": case_id,
                "instruction": instruction,
                "input": spec.english_task,
                "output": spec.render_formula(robot_count=robot_count),
                "metadata": {
                    "case_id": case_id,
                    "workspace_name": spec.workspace_name,
                },
            }
        )
    return records


def write_case_records(output_path: Path, records: Iterable[dict]) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
