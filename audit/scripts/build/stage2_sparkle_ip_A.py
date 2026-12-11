import json,time
from stage2_A import ROOT,metadata,run
# Use slot 0 only once both Lean-MLIR builds have exited; at most 16 threads total.
while not (ROOT/'audit/stage2/lean-mlir.result.json').exists():time.sleep(5)
# Avoid different pinned toolchains rebuilding Sparkle concurrently.
while not (ROOT/'audit/stage2/sparkle.result.json').exists() or not (ROOT/'audit/stage2/sparkle-sidecar.result.json').exists():time.sleep(5)
plan=next(p for p in json.loads((ROOT/'audit/stage2/plans.json').read_text()) if p['name']=='sparkle-ip')
metadata(plan);run(plan['name'],plan['scope'],plan['commands'],0,7200)
