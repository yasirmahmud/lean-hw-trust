"""C5 variance study (DECISIONS A4): 3 extra repeats of 5 EPFL pairs and 4 AOKI multipliers, same pipelines.

Results: cost/variance/results.jsonl (item, rep, steps); work in cost/variance/work/<rep>/<item>/.
Usage: python3 cost/variance.py [--jobs N] [--reps 3]
"""
import argparse, concurrent.futures, json, socket, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / 'tools'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pipelines
from measure import ROOT

OUT = ROOT / 'cost/variance'
EPFL = ['bar', 'max', 'arbiter', 'voter', 'mem_ctrl']
AOKI = ['bp-ar-cs', 'sp-ct-rb', 'sp-ba-cl', 'bp-cn-lf']
EB = ROOT / 'benchmarks/epfl'


def job(item, rep, args):
    w = args.out / 'work' / str(rep) / item
    t0 = time.strftime('%Y-%m-%dT%H:%M:%S')
    if item in EPFL:
        r = pipelines.cec(item, EB / 'original' / f'{item}.aig', EB / 'optimized' / f'{item}.aig', w,
                          timeout=args.timeout, lean_timeout=args.lean_timeout)
    else:
        r = pipelines.amulet(item, ROOT / 'benchmarks/aoki' / f'{item}.aig', w,
                             timeout=args.timeout, lean_timeout=args.lean_timeout)
    r.update(item=item, rep=rep, family='epfl' if item in EPFL else 'aoki', host=socket.gethostname(),
             started=t0, finished=time.strftime('%Y-%m-%dT%H:%M:%S'))
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--jobs', type=int, default=4)
    ap.add_argument('--reps', type=int, default=3)
    ap.add_argument('--timeout', type=int, default=3600)
    ap.add_argument('--lean-timeout', type=int, default=7200)
    ap.add_argument('--out', type=Path, default=OUT)
    ap.add_argument('--epfl', nargs='*', default=None, help='EPFL designs (default: the variance subset)')
    ap.add_argument('--no-aoki', action='store_true')
    args = ap.parse_args()
    args.out = args.out.resolve(); args.out.mkdir(parents=True, exist_ok=True)
    if args.epfl is not None:
        EPFL[:] = args.epfl
    work = [(it, rep) for rep in range(1, args.reps + 1) for it in EPFL + ([] if args.no_aoki else AOKI)]
    with concurrent.futures.ThreadPoolExecutor(args.jobs) as ex, (args.out / 'results.jsonl').open('a') as fh:
        futs = {ex.submit(job, it, rep, args): (it, rep) for it, rep in work}
        for f in concurrent.futures.as_completed(futs):
            try:
                r = f.result()
            except Exception as e:
                r = dict(item=futs[f][0], rep=futs[f][1], error=repr(e))
            fh.write(json.dumps(r) + '\n'); fh.flush()
            print(r['item'], r['rep'], {k: (v['ok'], v['cpu']) for k, v in r.get('steps', {}).items()},
                  r.get('error', ''), flush=True)


if __name__ == '__main__':
    main()
