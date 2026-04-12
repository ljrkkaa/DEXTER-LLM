#!/usr/bin/env python3
from __future__ import annotations

import argparse
from dataclasses import asdict
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mrta.nl2ltl.backend_vllm import VLLMTranslator
from mrta.nl2ltl.logging_utils import append_jsonl
from mrta.nl2ltl.runtime import NL2LTLPipeline, PipelineConfig
from mrta.nl2ltl.spec_types import TranslationResult
from mrta.solver import solve_formula


class PassthroughTranslator:
    def translate(self, task_text: str, instruction: str) -> TranslationResult:
        return TranslationResult(
            raw_generation=task_text,
            normalized_formula=task_text,
        )


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run the LTL_MRTA NL2LTL pipeline on a built-in case, task text, or explicit formula."
    )
    parser.add_argument("--case", type=int, default=None)
    parser.add_argument("--task-text", type=str, default=None)
    parser.add_argument("--formula", type=str, default=None)
    parser.add_argument("--workspace-name", type=str, default="case1")
    parser.add_argument("--robot-count", type=int, default=None)
    parser.add_argument("--base-model", type=str, default=None)
    parser.add_argument("--lora-path", type=str, default=None)
    parser.add_argument("--tensor-parallel-size", type=int, default=1)
    parser.add_argument("--cuda-visible-devices", type=str, default=None)
    parser.add_argument("--disable-thinking", action="store_true")
    parser.add_argument("--use-base-only", action="store_true")
    parser.add_argument("--skip-solver", action="store_true")
    parser.add_argument("--log-file", type=str, default=None)
    return parser


def build_translator(args) -> object:
    if args.formula and not args.task_text and not args.base_model and not args.lora_path:
        return PassthroughTranslator()

    if not args.base_model:
        raise ValueError("Provide --base-model when using NL2LTL translation.")

    return VLLMTranslator(
        workspace_name=args.workspace_name,
        base_model=args.base_model,
        lora_path=args.lora_path,
        tensor_parallel_size=args.tensor_parallel_size,
        cuda_visible_devices=args.cuda_visible_devices,
        enable_thinking=not args.disable_thinking,
        use_base_only=args.use_base_only,
    )


def main() -> None:
    args = build_arg_parser().parse_args()
    translator = build_translator(args)
    solver = None if args.skip_solver else solve_formula
    pipeline = NL2LTLPipeline(
        translator=translator,
        solver=solver,
        config=PipelineConfig(workspace_name=args.workspace_name),
    )
    result = pipeline.run(
        case_id=args.case,
        task_text=args.task_text,
        formula=args.formula,
        robot_count=args.robot_count,
    )

    payload = {
        "task_text": result.task_text,
        "translation": asdict(result.translation),
        "validation": asdict(result.validation),
        "solver_result": (
            asdict(result.solver_result)
            if hasattr(result.solver_result, "__dataclass_fields__")
            else result.solver_result
        ),
    }
    if args.log_file:
        append_jsonl(Path(args.log_file), payload)
    print(payload)


if __name__ == "__main__":
    main()
