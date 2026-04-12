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
        description="Export built-in LTL_MRTA cases as NL2LTL jsonl records."
    )
    parser.add_argument(
        "--output",
        type=str,
        default="data/case_dataset.jsonl",
        help="Output jsonl path",
    )
    parser.add_argument(
        "--robot-count",
        type=int,
        default=8,
        help="Robot count to use for parameterized case 9/10 formulas",
    )
    parser.add_argument(
        "--cases",
        type=int,
        nargs="*",
        default=None,
        help="Subset of case ids to export",
    )
    return parser


def main() -> None:
    args = build_arg_parser().parse_args()
    records = build_case_records(case_ids=args.cases, robot_count=args.robot_count)
    output_path = Path(args.output)
    write_case_records(output_path, records)
    print(f"Wrote {len(records)} records to {output_path.resolve()}")


if __name__ == "__main__":
    main()
