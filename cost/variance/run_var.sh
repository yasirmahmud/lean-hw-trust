#!/bin/bash
cd "${LHW_ROOT:-$(cd "$(dirname "$0")/../.." && pwd)}"
python3 cost/variance.py --jobs 4 > cost/variance/run_var.out 2>&1
echo $? > cost/variance/run_var.exit
