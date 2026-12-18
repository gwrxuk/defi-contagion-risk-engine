#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONPATH=src
PYTHON=${PYTHON:-python3.12}
"$PYTHON" -m defi_risk.cli snapshot --mode fixture --out outputs/snapshot.json
"$PYTHON" -m defi_risk.cli stress --snapshot outputs/snapshot.json --out outputs/
head -16 outputs/report.md
