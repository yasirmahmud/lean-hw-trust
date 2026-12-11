#!/usr/bin/env python3
"""G2: run lean-hw-audit on every remaining Experiment-1 scope and compare with audit/trust.

Usage (from the repository root):
  python3 -B tools/lean-hw-audit/test/results_all/run_all.py run [PROJECT ...]   # sequential, one Lean process
  python3 -B tools/lean-hw-audit/test/results_all/run_all.py compare            # writes comparisons_all.json

Module selection and documented/supplemental labels are reproduced with the original
tools/trust_audit.py logic (plan_modules + olean_exists), as run_tests.sh does for LNSym.
"""
import collections
import csv
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import time

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
TOOL = ROOT / 'tools/lean-hw-audit/lean_hw_audit.py'
CLASSES = ['kernel', 'bv_decide', 'native_decide', 'custom_axiom', 'kernel_skipped', 'sorry']
ORDER = ['HDLean', 'ruby-lean', 'wavelet', 'sail-riscv-lean', 'sparkle-ip', 'sparkle', 'lean-mlir',
         'LeanHardware', 'graphiti', 'systolic-abft-checker']
SYSTOLIC = ROOT / 'artifacts/systolic-abft-checker/lean'
SYSTOLIC_OLEAN = HERE / 'systolic-abft-checker-olean'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def plan_args(name):
    """(project_dir, tool args, modules, documented) with the original selection rules."""
    if name == 'systolic-abft-checker':
        return SYSTOLIC, ['--modules', 'AbftChecker', '--extra-path', str(SYSTOLIC_OLEAN)], ['AbftChecker'], ['AbftChecker']
    ta = load('trust_audit', ROOT / 'tools/trust_audit.py')
    plan = next(p for p in json.loads((ROOT / 'audit/stage2/plans.json').read_text()) if p['name'] == name)
    scope = ROOT / plan['scope']
    mods = [(m, k) for m, k in ta.plan_modules(plan) if ta.olean_exists(scope, m, name)]
    clean = lambda m: m.replace('«', '').replace('»', '')
    modules = sorted(clean(m) for m, _ in mods)
    documented = sorted(clean(m) for m, k in mods if k == 'documented')
    args = ['--modules'] + modules
    # --documented needs >= 1 name; with none (sparkle-ip) the tool labels every module documented.
    if documented and documented != modules:
        args += ['--documented'] + documented
    if name in ta.EXTRA:
        args += ['--extra-path'] + ta.EXTRA[name]
    # trust_audit.olean_exists accepted any non-package **/.lake/build/lib/lean under the scope; lean-hw-audit
    # only accepts its own build tree plus --extra-path, so pass the in-repo path packages' build trees.
    nested = sorted(set(str(lib.relative_to(scope)) for lib in scope.glob('*/.lake/build/lib/lean')
                        if any((lib / (m.replace('.', '/') + '.olean')).is_file() for m in modules)
                        and not any((scope / '.lake/build/lib/lean' / (m.replace('.', '/') + '.olean')).is_file()
                                    for m in modules if (lib / (m.replace('.', '/') + '.olean')).is_file())))
    if nested:
        args += (['--extra-path'] if name not in ta.EXTRA else []) + nested
    return scope, args, modules, documented


def compile_systolic():
    """check.sh runs `lean AbftChecker.lean` without -o; write an olean outside the artifact."""
    SYSTOLIC_OLEAN.mkdir(parents=True, exist_ok=True)
    pin = (SYSTOLIC / 'lean-toolchain').read_text().strip()
    lean = Path.home() / '.elan/toolchains' / pin.replace('/', '--').replace(':', '---') / 'bin/lean'
    start = time.monotonic()
    proc = subprocess.run([str(lean), '-j2', '-o', str(SYSTOLIC_OLEAN / 'AbftChecker.olean'), 'AbftChecker.lean'],
                          cwd=str(SYSTOLIC), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    (SYSTOLIC_OLEAN / 'compile.log').write_text(proc.stdout)
    return proc.returncode, round(time.monotonic() - start, 3)


def run(names):
    for name in names:
        dest = HERE / name
        dest.mkdir(parents=True, exist_ok=True)
        meta = {}
        if name == 'systolic-abft-checker':
            code, secs = compile_systolic()
            meta['olean_compile'] = {'exit': code, 'seconds': secs, 'command': 'lean -j2 -o <results_all>/systolic-abft-checker-olean/AbftChecker.olean AbftChecker.lean'}
        scope, args, modules, documented = plan_args(name)
        cmd = [sys.executable, '-B', str(TOOL), str(scope)] + args + ['--out', str(dest), '--jobs', '2']
        print('== {} ({} modules, {} documented)'.format(name, len(modules), len(documented)), flush=True)
        start = time.monotonic()
        with (dest / 'tool_stdout.log').open('w') as fh:
            proc = subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT)
        meta.update({'project': name, 'exit_code': proc.returncode, 'wall_seconds': round(time.monotonic() - start, 3),
                     'modules': len(modules), 'documented_modules': len(documented),
                     'command': [str(c) for c in cmd]})
        (dest / 'run_meta.json').write_text(json.dumps(meta, indent=2) + '\n')
        print('   exit {} in {:.1f}s'.format(proc.returncode, meta['wall_seconds']), flush=True)


def expected_exit(c):
    return 1 if any(c[k] for k in ('sorry', 'custom_axiom', 'kernel_skipped')) else 2 if c['native_decide'] else 0


def compare(explanations):
    tool = load('lean_hw_audit', TOOL)
    baselines = {}
    with (ROOT / 'audit/trust/summary.csv').open() as fh:
        for row in csv.DictReader(fh):
            baselines[(row['project'], row['kind'])] = dict((k, int(row[k])) for k in CLASSES)
    prior_rows = collections.defaultdict(dict)
    with (ROOT / 'audit/trust/theorems_classified.tsv').open() as fh:
        for row in csv.DictReader(fh, delimiter='\t'):
            # keyed by (theorem, module): a few names are declared in two modules that cannot be imported together
            prior_rows[row['project']][(row['theorem'], tool.clean_module(row['module']))] = (
                row['kind'], row['class'], sorted(set(row['axioms'].split(',')) - {''}))
    results, all_ok = [], True
    for name in ORDER:
        dest = HERE / name
        meta = json.loads((dest / 'run_meta.json').read_text()) if (dest / 'run_meta.json').exists() else {}
        if not (dest / 'summary.json').exists():
            results.append({'project': name, 'error': 'no summary.json', 'exit_code': meta.get('exit_code'),
                            'runtime_seconds': meta.get('wall_seconds'), 'explanation': explanations.get(name, {}).get('run', '')})
            all_ok = False
            continue
        summary = json.loads((dest / 'summary.json').read_text())
        relabel = name == 'sparkle-ip'  # all modules supplemental; the CLI cannot express an empty documented set
        current = {}
        with (dest / 'theorems.tsv').open() as fh:
            for row in csv.DictReader(fh, delimiter='\t'):
                kind = 'supplemental' if relabel else row['kind']
                current[(row['theorem'], row['module'])] = (kind, row['class'], sorted(set(row['axioms'].split(',')) - {''}))
        prior = prior_rows[name]
        diffs = [{'theorem': t[0], 'module': t[1], 'expected': prior.get(t), 'got': current.get(t)}
                 for t in sorted(set(prior) | set(current)) if prior.get(t) != current.get(t)]
        kinds = sorted(k for (p, k) in baselines if p == name)
        comps = []
        for kind in kinds:
            expected = baselines[(name, kind)]
            got = summary['counts_by_kind']['documented' if relabel else kind]
            comps.append({'kind': kind, 'expected': expected, 'got': got, 'exact_agreement': expected == got,
                          'explanation': explanations.get(name, {}).get(kind, '')})
        total_expected = collections.Counter()
        for kind in kinds:
            total_expected.update(baselines[(name, kind)])
        exp_exit = expected_exit(dict((k, total_expected[k]) for k in CLASSES))
        agree = all(c['exact_agreement'] for c in comps) and not diffs
        all_ok = all_ok and agree and summary['exit_code'] == exp_exit
        diff_kinds = collections.Counter()
        for d in diffs:
            e, g = d['expected'], d['got']
            if e is None:
                diff_kinds['only_in_tool'] += 1
            elif g is None:
                diff_kinds['only_in_original'] += 1
            else:
                for i, field in enumerate(['kind', 'class', 'axioms']):
                    if e[i] != g[i]:
                        diff_kinds[field + '_differs'] += 1
        results.append({'project': name, 'comparisons': comps,
                        'exact_agreement': agree,
                        'theorem_level_differences': diffs, 'theorem_level_difference_summary': dict(diff_kinds),
                        'theorems_original': len(prior), 'theorems_tool': len(current),
                        'explanation': explanations.get(name, {}).get('theorem_level', ''),
                        'runtime_seconds': summary['runtime_seconds'], 'wall_seconds': meta.get('wall_seconds'),
                        'crosschecks': summary['crosschecks']['count'], 'mismatches': summary['crosschecks']['mismatches'],
                        'import_conflict_splits': len(summary['import_conflict_splits']),
                        'batches': len(summary['batches']), 'generated_excluded': summary['generated_excluded'],
                        'native_impl_findings': len(summary['native_impl_findings']),
                        'exit_code': summary['exit_code'], 'expected_exit_code': exp_exit,
                        'modules': len(summary['modules']), 'documented_modules': len(summary['documented_modules']),
                        'extra': meta.get('olean_compile')})
        print('{:<22} agree={} diffs={} exit={} (expected {}) {:.1f}s'.format(
            name, agree, len(diffs), summary['exit_code'], exp_exit, summary['runtime_seconds']))
        for c in comps:
            if not c['exact_agreement']:
                print('   {} expected={} got={}'.format(c['kind'], c['expected'], c['got']))
        if diffs:
            print('   ', dict(diff_kinds))
    skipped = [{'project': 'sparkle-sidecar', 'skipped': True,
                'explanation': explanations.get('sparkle-sidecar', {}).get('run', '')}]
    (HERE / 'comparisons_all.json').write_text(json.dumps({'all_exact': all_ok, 'results': results, 'skipped': skipped},
                                                          indent=2, sort_keys=True) + '\n')


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2:] or ORDER)
    else:
        expl = HERE / 'explanations.json'
        compare(json.loads(expl.read_text()) if expl.exists() else {})
