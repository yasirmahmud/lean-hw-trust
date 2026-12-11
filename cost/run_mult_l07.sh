#!/bin/bash
cd "${LHW_ROOT:-$(cd "$(dirname "$0")/.." && pwd)}"
until [ -f cost/epfl_l07.exit ]; do sleep 60; done
for r in 1 2 3; do python3 cost/multipliers.py sweep2 4:alg 6:alg 8:alg 10:alg 12:alg 14:alg 16:alg 20:alg 24:alg 32:alg 48:alg 64:alg  --jobs 4 --out cost/mult_l07 --tag .rep$r >> cost/mult_l07.out 2>&1; done
echo $? > cost/mult_l07.exit
