#!/bin/bash
cd "${LHW_ROOT:-$(cd "$(dirname "$0")/../.." && pwd)}"
python3 cost/epfl_cec.py --jobs 8 --timeout 3600 --lean-timeout 7200 hyp div mem_ctrl log2 multiplier sqrt square voter sin bar max i2c adder priority cavlc router int2float ctrl arbiter dec > cost/epfl/run_full.out 2>&1
echo $? > cost/epfl/run_full.exit
