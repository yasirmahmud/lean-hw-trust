#!/bin/bash
cd "${LHW_ROOT:-$(cd "$(dirname "$0")/.." && pwd)}"
python3 cost/variance.py --jobs 4 --reps 3 --no-aoki --out cost/epfl_l07 --epfl adder arbiter bar cavlc ctrl dec i2c int2float max mem_ctrl multiplier priority router voter > cost/epfl_l07.out 2>&1
echo $? > cost/epfl_l07.exit
