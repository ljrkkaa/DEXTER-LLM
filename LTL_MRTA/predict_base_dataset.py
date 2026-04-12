#!/usr/bin/env python3
"""Generate NL2LTL predictions for jsonl datasets using the shared vLLM backend."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Iterable, List

from mrta.nl2ltl.backend_vllm import VLLMTranslator
from mrta.nl2ltl.prompts import build_instruction


DEFAULT_MODEL_PATH = (
    "/data/ljr/llm_experiments/LLaMA-Factory/saves/qwen_datasetV3_sft/Qwen3-1.7B_sftV3_lr7e-5_warmup50"
)
DEFAULT_INPUT_FILE = (
    "/data/ljr/llm_experiments/ljr_ltl_datasetV3/nl2ltl_cot.jsonl"
)
DEFAULT_OUTPUT_DIR = "/data/ljr/llm_experiments/ljr_ltl_datasetV3/predictions"
DEFAULT_OUTPUT_FILE = "nl2ltl_sft_predV3.jsonl"


def load_inputs(input_path: Path) -> List[dict]:
    items: List[dict] = []
    with input_path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                items.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return items


def write_outputs(output_path: Path, items: Iterable[dict]) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as handle:
        for item in items:
            handle.write(json.dumps(item, ensure_ascii=False) + "\n")


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate NL2LTL predictions with the shared vLLM backend",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--workspace-name", type=str, default="case1")
    parser.add_argument("--lora-path", type=str, default=None)
    parser.add_argument("--base-model", type=str, default=DEFAULT_MODEL_PATH)
    parser.add_argument("--input-file", type=str, default=DEFAULT_INPUT_FILE)
    parser.add_argument("--output-dir", type=str, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--output-file", type=str, default=DEFAULT_OUTPUT_FILE)
    parser.add_argument("--instruction", type=str, default=build_instruction())
    parser.add_argument("--temperature", type=float, default=0.6)
    parser.add_argument("--top-p", type=float, default=0.9)
    parser.add_argument("--max-new-tokens", type=int, default=512)
    parser.add_argument("--repetition-penalty", type=float, default=1.2)
    parser.add_argument("--tensor-parallel-size", type=int, default=2)
    parser.add_argument("--gpu-mem-util", type=float, default=0.8)
    parser.add_argument("--max-model-len", type=int, default=4096)
    parser.add_argument("--cuda-visible-devices", type=str, default="0,1,2,3")
    parser.add_argument("--disable-thinking", action="store_true")
    parser.add_argument("--use-base-only", action="store_true")
    return parser


def main() -> None:
    args = build_arg_parser().parse_args()
    input_path = Path(args.input_file)
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    items = load_inputs(input_path)
    translator = VLLMTranslator(
        workspace_name=args.workspace_name,
        base_model=args.base_model,
        lora_path=args.lora_path,
        tensor_parallel_size=args.tensor_parallel_size,
        gpu_memory_utilization=args.gpu_mem_util,
        max_model_len=args.max_model_len,
        temperature=args.temperature,
        top_p=args.top_p,
        max_new_tokens=args.max_new_tokens,
        repetition_penalty=args.repetition_penalty,
        cuda_visible_devices=args.cuda_visible_devices,
        enable_thinking=not args.disable_thinking,
        use_base_only=args.use_base_only,
    )

    task_texts = []
    for item in items:
        task_texts.append(item.get("input") or item.get("instruction", ""))

    results = translator.translate_batch(task_texts, args.instruction)
    for item, result in zip(items, results):
        item["prediction"] = result.normalized_formula
        if result.thinking:
            item["thinking"] = result.thinking
        item["raw_generation"] = result.raw_generation

    output_path = Path(args.output_dir) / args.output_file
    write_outputs(output_path, items)
    print(f"Wrote {len(items)} predictions to {output_path.resolve()}")


if __name__ == "__main__":
    main()
