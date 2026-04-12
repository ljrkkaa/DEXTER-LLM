#!/usr/bin/env bash
set -euo pipefail

CONFIG_PATH="${1:-training/nl2ltl_grpo/grpo_config.yaml}"

echo "Using config: ${CONFIG_PATH}"
echo "This repository provides the reward/data pipeline and a default config."
echo "Hook this config into your GRPO-capable trainer, for example under LLaMA-Factory, OpenRLHF, or TRL."
