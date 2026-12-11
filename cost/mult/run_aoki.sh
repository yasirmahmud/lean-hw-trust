#!/bin/bash
cd "${LHW_ROOT:-$(cd "$(dirname "$0")/../.." && pwd)}"
python3 cost/multipliers.py aoki --jobs 4 --timeout 3600 --lean-timeout 7200 > cost/mult/run_aoki.out 2>&1
echo $? > cost/mult/run_aoki.exit
