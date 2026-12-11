import json,time
from pathlib import Path
from stage2_A import ROOT,metadata,run
# Depends on the completed attempt-3 rebuild; no competing build of the same scope.
while not (ROOT/'audit/stage2/lean-mlir-rebuild.result.json').exists():time.sleep(5)
plan=next(p for p in json.loads((ROOT/'audit/stage2/plans.json').read_text()) if p['name']=='lean-mlir')
metadata(plan)
run(plan['name'],plan['scope'],plan['commands'],0,7200)
