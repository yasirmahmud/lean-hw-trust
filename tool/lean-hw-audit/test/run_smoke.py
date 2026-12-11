#!/usr/bin/env python3
"""Optional focused regressions; uses the locally installed Lean 4.35 toolchain."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
TOOL = HERE.parent / 'lean_hw_audit.py'
spec = importlib.util.spec_from_file_location('audit_tool', str(TOOL))
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


def verify_recorded():
    """Also callable to validate existing fixture runs without rerunning Lean."""
    native = json.loads((HERE / 'results/native-fixture/summary.json').read_text())
    assert native['exit_code'] == 2 and native['counts']['native_decide'] == 1
    assert any(f['status'] == 'resolved' and f['constants'] == ['evaluated']
               for f in native['native_impl_findings'])
    weak = json.loads((HERE / 'results/weak-fixture/summary.json').read_text())
    assert weak['exit_code'] == 1
    assert all(weak['counts'][c] == 1 for c in ('native_decide', 'custom_axiom', 'kernel_skipped', 'sorry'))
    conflict = json.loads((HERE / 'results/conflict-fixture/summary.json').read_text())
    assert conflict['exit_code'] == 1 and conflict['counts']['custom_axiom'] == 2
    assert len(conflict['batches']) == 2 and conflict['import_conflict_splits']
    assert all(not x['crosschecks']['mismatches'] for x in (native, weak, conflict))
    return dict((name, {'counts': x['counts'], 'exit_code': x['exit_code'],
                        'runtime_seconds': x['runtime_seconds']})
                for name, x in [('native', native), ('weak', weak), ('conflict', conflict)])


def main():
    start = time.monotonic()
    assert tool.classify(['sorryAx', 'A'])[0] == 'sorry'
    assert tool.classify(['A', 'Lean.ofReduceBool'])[0] == 'custom_axiom'
    assert tool.classify(['Lean.ofReduceBool', 'MARK.bv_decide'])[0] == 'bv_decide'
    assert tool.classify(['propext', 'Classical.choice', 'Quot.sound'])[0] == 'kernel'
    text = tool.strip_comments('/- /- sorry -/ admit -/\n"native_decide"\ntheorem t : True := by trivial -- sorry\n')
    assert not any(s in text for s in ('sorry', 'admit', 'native_decide'))
    scope = HERE / 'fixture'
    assert tool.library_roots(scope, ['FixtureLibrary']) == ['NativeFixture', 'WeakFixture']
    build = scope / '.lake/build/lib/lean'
    build.mkdir(parents=True, exist_ok=True)
    compiler, env = tool.lean_environment(scope, [], 1)
    for mod in ('NativeFixture', 'WeakFixture', 'ConflictA', 'ConflictB'):
        proc = subprocess.run([compiler, '-j1', '--tstack=1000000', '-o', str(build / (mod + '.olean')),
                               str(scope / (mod + '.lean'))], cwd=str(scope), env=env,
                              preexec_fn=tool.unlimited_stack, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, universal_newlines=True)
        (scope / (mod + '.build.log')).write_text(proc.stdout)
        assert proc.returncode == 0, proc.stdout
    cases = [('native-fixture', ['--modules', 'NativeFixture'], 2),
             ('weak-fixture', ['--lib', 'FixtureLibrary'], 1),
             ('conflict-fixture', ['--modules', 'ConflictA', 'ConflictB'], 1)]
    for name, args, code in cases:
        proc = subprocess.run([sys.executable, str(TOOL), str(scope)] + args +
                              ['--out', str(HERE / 'results' / name)])
        assert proc.returncode == code
    for args in ([], [str(scope), '--jobs', '3'],
                 [str(scope), '--modules', 'Missing', '--out', str(HERE / 'error-output')]):
        proc = subprocess.run([sys.executable, str(TOOL)] + args,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
        assert proc.returncode == 3
    results = {'python': sys.version, 'passed': True, 'results': verify_recorded(),
               'runtime_seconds': round(time.monotonic() - start, 3)}
    (HERE / 'smoke_results.json').write_text(json.dumps(results, indent=2, sort_keys=True) + '\n')
    print('Focused classification, scanner, library mapping, native override, import conflict and exit tests passed')


if __name__ == '__main__':
    if sys.argv[1:] == ['--verify-recorded']:
        recorded = verify_recorded()
        dest = HERE / 'smoke_results.json'
        prior = json.loads(dest.read_text()) if dest.exists() else {}
        prior.update({'passed': True, 'fixture_results': recorded, 'recorded_fixture_verification': 'passed'})
        dest.write_text(json.dumps(prior, indent=2, sort_keys=True) + '\n')
        print('Recorded native override, weak-class and import-conflict runs verified')
    else:
        main()
