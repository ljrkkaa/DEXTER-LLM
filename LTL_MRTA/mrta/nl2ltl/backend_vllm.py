from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Iterable, List, Tuple

from .normalizer import normalize_formula, strip_thinking
from .prompts import build_system_prompt
from .spec_types import TranslationResult
from .vocabulary import get_workspace_regions


THINKING_TOKEN_ID = 151668


def read_adapter_config(lora_path: Path) -> Tuple[str, int]:
    adapter_config_path = lora_path / "adapter_config.json"
    if not adapter_config_path.exists():
        raise FileNotFoundError(f"adapter_config.json not found under {lora_path}")

    with adapter_config_path.open("r", encoding="utf-8") as handle:
        adapter_config = json.load(handle)

    base_model_path = adapter_config.get("base_model_name_or_path")
    if not base_model_path:
        raise ValueError("base_model_name_or_path missing in adapter_config.json")
    return base_model_path, int(adapter_config.get("r", 64))


def build_messages(system_prompt: str, instruction: str, input_text: str) -> List[dict]:
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"{instruction}\n\n{input_text}".strip()},
    ]


def extract_prediction_text(raw_text: str) -> str:
    return strip_thinking(raw_text)


def split_thinking(tokenizer, token_ids: List[int], fallback_text: str) -> Tuple[str, str]:
    full_text = fallback_text.strip()
    if "</think>" in full_text:
        response = extract_prediction_text(full_text)
        if "<think>" in full_text:
            thinking = (
                full_text.split("<think>", maxsplit=1)[-1]
                .split("</think>", maxsplit=1)[0]
                .strip()
            )
        else:
            thinking = ""
        return thinking, response

    if token_ids:
        try:
            index = len(token_ids) - token_ids[::-1].index(THINKING_TOKEN_ID)
            thinking = tokenizer.decode(token_ids[:index], skip_special_tokens=True).strip()
            response = tokenizer.decode(token_ids[index:], skip_special_tokens=True).strip()
            if response:
                return thinking, response
        except ValueError:
            pass

    return "", full_text


class VLLMTranslator:
    def __init__(
        self,
        *,
        workspace_name: str,
        base_model: str,
        lora_path: str | None = None,
        tensor_parallel_size: int = 1,
        gpu_memory_utilization: float = 0.8,
        max_model_len: int = 4096,
        temperature: float = 0.6,
        top_p: float = 0.9,
        max_new_tokens: int = 512,
        repetition_penalty: float = 1.2,
        cuda_visible_devices: str | None = None,
        enable_thinking: bool = True,
        use_base_only: bool = False,
    ) -> None:
        self.workspace_name = workspace_name
        self.base_model = base_model
        self.lora_path = lora_path
        self.tensor_parallel_size = tensor_parallel_size
        self.gpu_memory_utilization = gpu_memory_utilization
        self.max_model_len = max_model_len
        self.temperature = temperature
        self.top_p = top_p
        self.max_new_tokens = max_new_tokens
        self.repetition_penalty = repetition_penalty
        self.cuda_visible_devices = cuda_visible_devices
        self.enable_thinking = enable_thinking
        self.use_base_only = use_base_only

        self._tokenizer = None
        self._llm = None
        self._lora_request = None
        self._sampling_params = None

    def _lazy_init(self) -> None:
        if self._llm is not None:
            return

        from transformers import AutoTokenizer
        from vllm import LLM, SamplingParams
        from vllm.lora.request import LoRARequest

        base_model_path = self.base_model
        max_lora_rank = None
        lora_path = Path(self.lora_path).resolve() if self.lora_path else None
        if not self.use_base_only and lora_path:
            base_model_path, max_lora_rank = read_adapter_config(lora_path)

        if self.cuda_visible_devices:
            os.environ["CUDA_VISIBLE_DEVICES"] = self.cuda_visible_devices

        self._tokenizer = AutoTokenizer.from_pretrained(
            base_model_path, trust_remote_code=True, use_fast=False
        )
        enable_lora = bool(lora_path) and not self.use_base_only
        self._llm = LLM(
            model=base_model_path,
            tokenizer=base_model_path,
            trust_remote_code=True,
            dtype="bfloat16",
            tensor_parallel_size=self.tensor_parallel_size,
            gpu_memory_utilization=self.gpu_memory_utilization,
            enable_lora=enable_lora,
            max_loras=1 if enable_lora else 0,
            max_lora_rank=max_lora_rank,
            max_model_len=self.max_model_len,
        )
        self._sampling_params = SamplingParams(
            temperature=self.temperature,
            top_p=self.top_p,
            max_tokens=self.max_new_tokens,
            repetition_penalty=self.repetition_penalty,
        )
        if enable_lora:
            self._lora_request = LoRARequest("nl2ltl_lora", 1, str(lora_path))

    def translate(self, task_text: str, instruction: str) -> TranslationResult:
        self._lazy_init()
        system_prompt = build_system_prompt(
            self.workspace_name, sorted(get_workspace_regions(self.workspace_name))
        )
        messages = build_messages(system_prompt, instruction, task_text)
        prompt = self._tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True,
            enable_thinking=self.enable_thinking,
        )
        output = self._llm.generate(
            [prompt],
            self._sampling_params,
            lora_request=self._lora_request,
            use_tqdm=False,
        )[0]
        candidate = output.outputs[0]
        thinking, prediction_text = split_thinking(
            self._tokenizer, candidate.token_ids, candidate.text
        )
        return TranslationResult(
            raw_generation=candidate.text,
            normalized_formula=normalize_formula(prediction_text),
            thinking=thinking,
        )

    def translate_batch(
        self, task_texts: Iterable[str], instruction: str
    ) -> List[TranslationResult]:
        self._lazy_init()
        system_prompt = build_system_prompt(
            self.workspace_name, sorted(get_workspace_regions(self.workspace_name))
        )
        prompts = [
            self._tokenizer.apply_chat_template(
                build_messages(system_prompt, instruction, text),
                tokenize=False,
                add_generation_prompt=True,
                enable_thinking=self.enable_thinking,
            )
            for text in task_texts
        ]
        outputs = self._llm.generate(
            prompts,
            self._sampling_params,
            lora_request=self._lora_request,
            use_tqdm=True,
        )
        results: List[TranslationResult] = []
        for output in outputs:
            candidate = output.outputs[0]
            thinking, prediction_text = split_thinking(
                self._tokenizer, candidate.token_ids, candidate.text
            )
            results.append(
                TranslationResult(
                    raw_generation=candidate.text,
                    normalized_formula=normalize_formula(prediction_text),
                    thinking=thinking,
                )
            )
        return results
