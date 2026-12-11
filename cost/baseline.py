"""Per-host Lean import baseline: N runs of controls/Baseline.lean (PacSat + Mathlib import only).
Appends to cost/epfl/controls/baselines.jsonl: {host, rep, cpu, wall, rss_mb, when}."""
import json, socket, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / 'tools'))
from measure import ROOT, PACSAT, run
C = ROOT / 'cost/epfl/controls'
n = int(sys.argv[1]) if len(sys.argv) > 1 else 5
host = socket.gethostname().split('.')[0]
for i in range(n):
    r = run(['lake', 'env', 'lean', C / 'Baseline.lean'], C / f'baseline_{host}_{i}.log', cwd=PACSAT, timeout=900)
    with (C / 'baselines.jsonl').open('a') as fh:
        fh.write(json.dumps(dict(host=host, rep=i, cpu=r['cpu'], wall=r['wall'], rss_mb=r['rss_mb'], exit=r['exit'],
                                 when=time.strftime('%Y-%m-%dT%H:%M:%S'))) + '\n')
