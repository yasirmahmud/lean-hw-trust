"""Finish the stage-2 commands left unfinished when Task A3 stopped (Codex usage limit).
Reuses stage2_A.run/metadata (same env, log format and core pinning), but MERGES with the
commands already recorded in <name>.progress.json instead of overwriting them."""
import json, sys, time, concurrent.futures
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage2_A as S

D = S.ROOT / 'audit/stage2'
plans = {p['name']: p for p in json.loads((D / 'plans.json').read_text())}
JOBS = [('lean-mlir', 0), ('sparkle-ip', 1), ('sparkle-sidecar', 2), ('sail-riscv-lean', 3)]

def finish(name, slot):
    p = plans[name]
    prog = D / (name + '.progress.json')
    done = json.loads(prog.read_text()) if prog.exists() else []
    todo = p['commands'][len(done):]
    t0 = time.monotonic()
    new = S.run(name, p['scope'], todo, slot=slot, limit=7200) if todo else {'commands': []}
    recs = done + new['commands']
    prog.write_text(json.dumps(recs, indent=2) + '\n')
    data = dict(name=name, scope=p['scope'], commands=recs,
                wall_time_s=round(sum(r['wall_time_s'] for r in recs), 3),
                complete=len(recs) == len(p['commands']),
                log_path=str((D / (name + '.log')).relative_to(S.ROOT)),
                finished_by='claude stage2_finish_claude.py (A3 stopped at Codex usage limit)')
    (D / (name + '.result.json')).write_text(json.dumps(data, indent=2) + '\n')
    if not (D / (name + '.modules.json')).exists():
        S.metadata(p)
    return name, [r['exit'] for r in recs], round(time.monotonic() - t0)

with concurrent.futures.ThreadPoolExecutor(4) as ex:
    for name, exits, secs in ex.map(lambda j: finish(*j), JOBS):
        print(f'{name}: exits={exits} this_run_s={secs}', flush=True)
