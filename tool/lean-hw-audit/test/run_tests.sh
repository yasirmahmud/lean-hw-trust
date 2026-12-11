#!/usr/bin/env bash
# Sequential: at most one audit Lean process, with two worker threads.
set -eu
cd "$(dirname "$0")/../../.."
export PYTHONDONTWRITEBYTECODE=1
python3 - <<'PY'
import csv
import json
from pathlib import Path
import subprocess
import sys
import time

root = Path.cwd()
tool = root / 'tool/lean-hw-audit/lean_hw_audit.py'
out = root / 'tool/lean-hw-audit/test/results'
out.mkdir(parents=True, exist_ok=True)
classes = ['kernel', 'bv_decide', 'native_decide', 'custom_axiom', 'kernel_skipped', 'sorry']
baselines = {}
with (root / 'audit/trust/summary.csv').open() as fh:
    for row in csv.DictReader(fh):
        baselines[(row['project'], row['kind'])] = dict((k, int(row[k])) for k in classes)
plans = json.loads((root / 'audit/stage2/plans.json').read_text())
plan = next(p for p in plans if p['name'] == 'LNSym')
meta = json.loads((root / 'audit/stage2/LNSym.modules.json').read_text())
modules = sorted(meta['modules'])
documented = set(plan.get('targets', []))
for query in meta['queries']:
    if query['exit'] == 0:
        documented.update(query['modules'])
lnargs = ['--modules'] + modules + ['--documented'] + sorted(documented)
cases = [('lambda-hdl', 'artifacts/lambda-hdl', [], 0),
         ('kaufmann_saccomani', 'artifacts/kaufmann_saccomani/tacas27-pac-sat-lean/src/pac_sat_lean', ['--lib', 'PacSat'], 0),
         ('LNSym', 'artifacts/LNSym', lnargs, 1)]
results = []
failed = False
for name, project, args, expected_exit in cases:
    dest = out / name
    start = time.monotonic()
    proc = subprocess.run([sys.executable, str(tool), str(root / project)] + args +
                          ['--out', str(dest), '--jobs', '2'])
    seconds = round(time.monotonic() - start, 3)
    if proc.returncode != expected_exit or not (dest / 'summary.json').exists():
        failed = True
        results.append({'project': name, 'error': 'Unexpected exit {}'.format(proc.returncode), 'runtime_seconds': seconds})
        continue
    summary = json.loads((dest / 'summary.json').read_text())
    comparisons = []
    for kind in (['documented', 'supplemental'] if name == 'LNSym' else ['documented']):
        expected = dict(baselines[(name, kind)])
        explanation = ''
        if name == 'kaufmann_saccomani':
            # trust_summary.py adds the separately audited archived example by hand.
            expected['native_decide'] -= 1
            explanation = 'PacSat library only: excludes archived examples/sp_ar_cl_4.lean (Amulet.is_multiplier, native_decide), injected into the old summary outside the stage-2 library audit.'
        actual = summary['counts_by_kind'][kind]
        equal = actual == expected
        failed = failed or not equal
        comparisons.append({'kind': kind, 'expected': expected, 'got': actual, 'exact_agreement': equal, 'explanation': explanation})
        print('{} {}: {} ({:.3f}s)'.format(name, kind, 'EXACT AGREEMENT' if equal else 'DIFFERENCE', seconds), flush=True)
        if not equal:
            print('  expected={} got={}'.format(expected, actual))
    # Compare every retained theorem's identity, module, kind, axioms and class as well.
    import importlib.util
    spec = importlib.util.spec_from_file_location('lean_hw_audit', str(tool))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    prior = {}
    for line in (root / 'audit/trust' / (name + '.tsv')).read_text().splitlines():
        theorem, mod, kind, axioms = (line.split('\t') + [''])[:4]
        if module.GEN.search(theorem):
            continue
        cls = module.classify(axioms.split(',') if axioms else [])[0]
        prior[theorem] = (module.clean_module(mod), kind, cls, sorted(set(axioms.split(',')) - {''}))
    current = {}
    with (dest / 'theorems.tsv').open() as fh:
        for row in csv.DictReader(fh, delimiter='\t'):
            current[row['theorem']] = (row['module'], row['kind'], row['class'], sorted(set(row['axioms'].split(',')) - {''}))
    differences = [{'theorem': thm, 'expected': prior.get(thm), 'got': current.get(thm)}
                   for thm in sorted(set(prior) | set(current)) if prior.get(thm) != current.get(thm)]
    failed = failed or bool(differences) or bool(summary['crosschecks']['mismatches'])
    print('  theorem-level comparison: {} differences; {} cross-checks, {} mismatches'.format(len(differences), summary['crosschecks']['count'], summary['crosschecks']['mismatches']), flush=True)
    results.append({'project': name, 'runtime_seconds': seconds, 'comparisons': comparisons,
                    'theorem_differences': differences, 'crosschecks': summary['crosschecks'],
                    'native_impl_findings': len(summary['native_impl_findings']), 'exit_code': proc.returncode})
(out / 'comparisons.json').write_text(json.dumps({'passed': not failed, 'results': results}, indent=2, sort_keys=True) + '\n')
sys.exit(1 if failed else 0)
PY
