"""Read-only twelve-project regression. Run with INPUT_ROOT --out OUTPUT.

Requires the recorded trust audit and leanchecker_full isolated builds beneath
INPUT_ROOT. Never evaluates Lake configuration or builds an input project.
"""
import argparse
import collections
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lean_trust_audit import cli, engine


def relocated(root, value):
    # Historical config files may contain paths from a different checkout.
    for marker in ('artifacts/', 'audit/'):
        if marker in value:
            return root / value[value.index(marker):]
    raise ValueError('Not a corpus input path: ' + value)


def records(path):
    with path.open() as fh:
        return list(csv.DictReader(fh, delimiter='\t'))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('inputs', type=Path)
    p.add_argument('--out', required=True, type=Path)
    p.add_argument('--jobs', type=int, choices=range(1, 5), default=2)
    p.add_argument('--scopes', nargs='+', help='Run a subset (full comparison requires all scopes)')
    p.add_argument('--resume', action='store_true', help='Reuse completed output summaries explicitly')
    a = p.parse_args()
    root, out = a.inputs.resolve(), a.out.resolve()
    protected = [root / name for name in ('artifacts', 'audit/trust', 'audit/leanchecker_full', 'paper')]
    if out == root or any(out == path or path in out.parents for path in protected):
        p.error('OUTPUT must be separate from input artifacts')
    out.mkdir(parents=True, exist_ok=True)
    configs = json.loads((root / 'audit/leanchecker_full/config.json').read_text())
    if a.scopes:
        configs = [c for c in configs if c['scope'] in a.scopes]
    classified = records(root / 'audit/trust/theorems_classified.tsv')
    with (root / 'audit/trust/summary.csv').open() as fh:
        historical_summary = list(csv.DictReader(fh))
    results, allrows = [], []
    for config in configs:
        scope = config['scope']
        project = relocated(root, config['cwd'])
        paths = [relocated(root, v) for v in config['lean_path'].split(os.pathsep)]
        # Include dependency roots for import resolution; the engine independently
        # inventories project code for native replacement tracing.
        modules = config['modules']
        kinds = {}
        for source in sorted((root / 'audit/trust').glob(scope + '*.lean')):
            for mod, kind in re.findall(r'\(`([^,]+), "(documented|supplemental)"\)', source.read_text()):
                kinds[mod.replace('«', '').replace('»', '')] = kind
        prior = [r for r in classified if r['project'] == scope]
        for r in prior:
            kinds[r['module'].replace('«', '').replace('»', '')] = r['kind']
        documented = [m for m in modules if kinds.get(m) == 'documented']
        argv = ['audit', str(project), '--out', str(out / scope), '--jobs', str(a.jobs), '--modules'] + modules
        own_paths = [v for v in paths if '/.lake/packages/' not in v.as_posix()]
        argv += ['--extra-path'] + [str(v) for v in own_paths]
        argv += ['--documented'] + documented
        wrapper = root / 'tools/bin/lean-cc-wrap'
        if wrapper.exists():
            argv += ['--lean-cc', str(wrapper)]
        (out / scope).mkdir(exist_ok=True)
        cli.dump(out / scope / 'arguments.json', argv)
        dest = out / scope / 'summary.json'
        print('SCOPE ' + scope, flush=True)
        try:
            saved_path = os.environ.get('LEAN_PATH')
            os.environ['LEAN_PATH'] = os.pathsep.join(str(v) for v in paths)
            try:
                summary = json.loads(dest.read_text()) if a.resume and dest.exists() else cli.audit(cli.parser().parse_args(argv))
            finally:
                if saved_path is None:
                    os.environ.pop('LEAN_PATH', None)
                else:
                    os.environ['LEAN_PATH'] = saved_path
            current = summary['theorems']
            expected = {}
            for r in prior:
                key = (r['module'].replace('«', '').replace('»', ''), r['theorem'])
                expected[key] = (r['kind'], r['class'], sorted(set(filter(None, r['axioms'].split(',')))))
            observed = {(r['module'], r['theorem']): (r['kind'], r['category'], r['axioms']) for r in current}
            raw_expected = {}
            for baseline in sorted((root / 'audit/trust').glob(scope + '*.tsv')):
                if not re.fullmatch(re.escape(scope) + r'(?:\.b[0-9]+)?\.tsv', baseline.name):
                    continue
                for line in baseline.read_text().splitlines():
                    theorem, mod, kind, axs = (line.split('\t') + [''])[:4]
                    if engine.GEN.search(theorem):
                        continue
                    axioms = sorted(set(filter(None, axs.split(','))))
                    raw_expected[(mod.replace('«', '').replace('»', ''), theorem)] = (kind, engine.classify(axioms)[0], axioms)
            raw_diffs = [{'module': k[0], 'theorem': k[1], 'expected': v, 'actual': observed.get(k)}
                         for k, v in sorted(raw_expected.items()) if observed.get(k) != v]
            raw_missing = [list(k) for k in sorted(set(expected) - set(raw_expected))]
            diffs = [{'module': k[0], 'theorem': k[1], 'expected': expected.get(k), 'actual': observed.get(k)}
                     for k in sorted(set(expected) | set(observed)) if expected.get(k) != observed.get(k)]
            # C0-C3 derived using the recorded category mapping (the classified
            # TSV does not itself contain a C-code column).
            profiles = [{'module': r['module'], 'theorem': r['theorem'], 'expected':
                         {'kernel': 'C3', 'bv_decide': 'C2', 'native_decide': 'C2'}.get(expected[(r['module'], r['theorem'])][1], 'C0'),
                         'actual': r['profile']} for r in current if (r['module'], r['theorem']) in expected]
            pdiffs = [r for r in profiles if r['expected'] != r['actual']]
            samples = []
            for batch in summary['batches']:
                raw = list(csv.reader((out / scope / (batch['stem'] + '.tsv')).read_text().splitlines(), delimiter='\t'))
                samples.extend({'batch': batch['stem'], 'ordinal': i + 1, 'theorem': r[0], 'module': r[1],
                                'generated_excluded': bool(engine.GEN.search(r[0]))} for i, r in enumerate(raw) if i % 25 == 0)
            cli.dump(out / scope / 'crosscheck-samples.json', samples)
            kind_diffs = []
            for historical in historical_summary:
                if historical['project'] != scope:
                    continue
                selected = [r for r in current if r['kind'] == historical['kind']]
                actual_counts = collections.Counter(r['category'] for r in selected)
                actual_counts['theorems'] = len(selected)
                for field in ['theorems'] + engine.CLASSES:
                    if actual_counts[field] != int(historical[field]):
                        kind_diffs.append({'kind': historical['kind'], 'field': field, 'expected': int(historical[field]), 'actual': actual_counts[field]})
            result = {'scope': scope, 'project': 'sparkle' if scope.startswith('sparkle') else scope,
                      'theorems': len(current), 'counts': summary['counts'], 'profiles': summary['profiles'],
                      'differences': diffs, 'raw_differences': raw_diffs, 'classified_only_records': raw_missing, 'profile_differences': pdiffs, 'crosschecks': summary['crosschecks'],
                      'summary_differences': kind_diffs, 'passed': not diffs and not raw_diffs and not pdiffs and not kind_diffs}
            allrows.extend(dict(r, scope=scope, project=result['project']) for r in current)
        except Exception as exc:
            kind_diffs = []
            for historical in historical_summary:
                if historical['project'] != scope:
                    continue
                selected = [r for r in current if r['kind'] == historical['kind']]
                actual_counts = collections.Counter(r['category'] for r in selected)
                actual_counts['theorems'] = len(selected)
                for field in ['theorems'] + engine.CLASSES:
                    if actual_counts[field] != int(historical[field]):
                        kind_diffs.append({'kind': historical['kind'], 'field': field, 'expected': int(historical[field]), 'actual': actual_counts[field]})
            result = {'scope': scope, 'passed': False, 'error': str(exc)}
        results.append(result)
        cli.dump(out / 'scopes.json', results)
    projects = []
    aliases = {'graphiti': 'Graphiti', 'sparkle': 'Sparkle', 'lean-mlir': 'Lean-MLIR', 'wavelet': 'Wavelet',
               'lambda-hdl': 'LambdaHDL', 'kaufmann_saccomani': 'PacSat (K--S)', 'systolic-abft-checker': 'systolic-abft'}
    table = (root / 'paper/tables/audit_summary.tex').read_text()
    for project in sorted(set(r['project'] for r in allrows)):
        rows = [r for r in allrows if r['project'] == project]
        counts = collections.Counter(r['category'] for r in rows)
        actual = [len(rows)] + [counts[k] for k in ('kernel', 'bv_decide', 'native_decide', 'custom_axiom', 'sorry')]
        line = next(l for l in table.splitlines() if l.startswith(aliases.get(project, project) + ' &'))
        expected = [int(v.strip().replace('{,}', '')) for v in line.split('&')[1:7]]
        scopes = [r for r in results if r.get('project') == project]
        projects.append({'project': project, 'theorems': len(rows), 'profiles': dict(collections.Counter(r['profile'] for r in rows)),
                         'counts': dict(counts), 'table3_actual': actual, 'table3_expected': expected,
                         'crosschecks': {k: sum(s['crosschecks'][k] for s in scopes) for k in ('count', 'mismatches')},
                         'passed': actual == expected and all(s['passed'] for s in scopes)})
    with (root / 'audit/trust/project_levels.csv').open() as fh:
        levels = {r['project']: r for r in csv.DictReader(fh)}
    level_aliases = dict(aliases, kaufmann_saccomani='PacSat (Kaufmann-Saccomani)', systolic_abft_checker='systolic-abft-checker')
    level_aliases['systolic-abft-checker'] = 'systolic-abft-checker'
    for project in projects:
        recorded = levels[level_aliases.get(project['project'], project['project'])]['all_theorems']
        cs = sorted(project['profiles'])
        actual = cs[0] if len(cs) == 1 else cs[0] + '-' + cs[-1]
        project['recorded_project_profile'] = recorded
        project['actual_checking_range'] = actual
        project['project_range_agrees'] = actual == recorded.split('/')[0].replace('–', '-')
        project['passed'] = project['passed'] and project['project_range_agrees']
    hashes = {str(f.relative_to(root)): hashlib.sha256(f.read_bytes()).hexdigest()
              for f in list((root / 'audit/trust').glob('*.tsv')) + [root / 'audit/trust/summary.csv', root / 'audit/trust/project_levels.csv', root / 'paper/tables/audit_summary.tex']}
    result = {'passed': len(projects) == 12 and all(r['passed'] for r in results) and all(r['passed'] for r in projects),
              'scopes': results, 'projects': projects, 'input_sha256': hashes}
    cli.dump(out / 'comparison.json', result)
    cli.dump(out / 'theorems.json', allrows)
    print(json.dumps(projects, indent=2), flush=True)
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
