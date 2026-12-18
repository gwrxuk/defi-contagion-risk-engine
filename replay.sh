#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONPATH=src
exec "${PYTHON:-python3.12}" -m defi_risk.replay
