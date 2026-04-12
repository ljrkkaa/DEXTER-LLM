# NL2LTL GRPO Training

This directory contains the scaffolding for second-stage reinforcement learning on top of the Qwen3-1.7B NL2LTL SFT checkpoint.

Workflow:
1. Export seed data with `python scripts/export_grpo_dataset.py`.
2. Generate model candidates with `predict_base_dataset.py` or the shared `VLLMTranslator`.
3. Score candidates with the planner-backed reward pipeline.
4. Launch GRPO with `run_grpo.sh` and adjust the curriculum configs as needed.
