#!/usr/bin/env bash
set -euo pipefail

python -m pytest -q tests/test_ckb_normalizer.py
python -m pytest -q tests/test_retrieval.py

rasa data validate | cat
rasa test nlu | cat
rasa test core | cat


