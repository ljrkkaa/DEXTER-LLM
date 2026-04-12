# NL2LTL + RL Design

## Goals

- Translate built-in and custom MRTA tasks from English to LTL.
- Validate formulas before entering the planner.
- Score candidate formulas with planner-backed rewards.
- Export consistent datasets for SFT and GRPO.

## Implemented modules

- `mrta/nl2ltl/case_registry.py`: canonical case metadata and formulas
- `mrta/nl2ltl/backend_vllm.py`: shared vLLM translator
- `mrta/nl2ltl/runtime.py`: translation + validation + optional solving pipeline
- `mrta/nl2ltl/rewards.py`: rule-based reward composition
- `mrta/solver.py`: unified formula solver entrypoint

## Next verification focus

- Run `scripts/run_nl2ltl_mrta.py` inside the `llama_factory` conda environment for planner-backed smoke tests.
- Compare built-in case outcomes between the old CLI entrypoints and the new unified solver.
