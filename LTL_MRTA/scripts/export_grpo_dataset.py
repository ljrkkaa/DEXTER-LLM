#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mrta.nl2ltl.dataset_builder import build_case_records, write_case_records


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Export built-in MRTA tasks as a GRPO-friendly jsonl dataset."
    )
    parser.add_argument("--output", type=str, default="training/nl2ltl_grpo/data/train.jsonl")
    parser.add_argument("--robot-count", type=int, default=8)
    parser.add_argument("--cases", type=int, nargs="*", default=None)
    return parser


def main() -> None:
    args = build_arg_parser().parse_args()
    records = build_case_records(case_ids=args.cases, robot_count=args.robot_count)
    for record in records:
        record["prompt"] = record["instruction"] + "\n\n" + record["input"]
        record["target"] = record.pop("output")
    output_path = Path(args.output)
    write_case_records(output_path, records)
    print(f"Wrote {len(records)} GRPO seed records to {output_path.resolve()}")


if __name__ == "__main__":
    main()
