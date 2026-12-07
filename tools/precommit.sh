#!/usr/bin/env bash
# Gate for content commits: validator clean AND browser smoke test PASS, or exit non-zero.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 tools/validate.py > /tmp/ticketdle-validate.log 2>&1 || { grep -E "FAIL|ERROR" /tmp/ticketdle-validate.log; exit 1; }
out="$(python3 tests/smoke.py 2>&1)" || { echo "$out" | grep -E "FAIL|PASS"; exit 1; }
echo "$out" | tail -1
