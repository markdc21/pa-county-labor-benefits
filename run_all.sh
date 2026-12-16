#!/usr/bin/env bash
# Rebuild every output from data/raw. Add --fetch to download fresh BLS data first.
set -euo pipefail
cd "$(dirname "$0")"
[[ "${1:-}" == "--fetch" ]] && python src/fetch_bls.py
python src/build_dataset.py
python src/analysis.py
python src/advanced.py
python src/sql_layer.py
python src/dashboard.py
pytest -q
