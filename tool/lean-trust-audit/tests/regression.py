"""Optional read-only corpus regression: python tests/regression.py INPUT_ROOT --out DIR."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import shutil
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lean_trust_audit import cli, engine


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inputs', type=Path)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    root, out = args.inputs.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    plans = [('lambda-hdl', root / 'artifacts/lambda-hdl', [], 304),
             ('HDLean', root / 'artifacts/HDLean', [], 880),
             ('kaufmann_saccomani', root / 'artifacts/kaufmann_saccomani/tacas27-pac-sat-lean/src/pac_sat_lean', ['--lib', 'PacSat'], 227)]
    records = []
    for name, project, extra, expected_count in plans:
        options = cli.parser().parse_args(['audit', str(project), '--out', str(out / name), '--jobs', '2'] + extra)
        summary = cli.audit(options)
        baseline = root / 'audit/trust' / (name + '.tsv')
        prior = {}
        for line in baseline.read_text().splitlines():
            theorem, module, kind, axioms = (line.split('\t') + [''])[:4]
            if engine.GEN.search(theorem): continue
            axs = sorted(set(axioms.split(',')) - {''})
            prior[(module.replace('«', '').replace('»', ''), theorem)] = (kind, engine.classify(axs)[0], axs)
        current = {(r['module'], r['theorem']): (r['kind'], r['category'], r['axioms']) for r in summary['theorems']}
        differences = [list(k) for k in sorted(set(prior) | set(current)) if prior.get(k) != current.get(k)]
        records.append({'project': name, 'theorems': len(current), 'counts': summary['counts'], 'profiles': summary['profiles'],
                        'baseline_sha256': hashlib.sha256(baseline.read_bytes()).hexdigest(), 'theorem_differences': differences,
                        'crosschecks': summary['crosschecks'], 'passed': not differences and len(current) == expected_count and summary['profiles'] == {'C3': expected_count}})
    # Table 3 includes a standalone archived theorem outside the Lake library build.
    project = plans[-1][1]
    archive = out / 'archive-project'; archive.mkdir(exist_ok=True)
    source = archive / 'ArchivedMultiplier.lean'
    shutil.copyfile(str(project / 'examples/sp_ar_cl_4.lean'), str(source))
    build = archive / '.lake/build/lib/lean'; build.mkdir(parents=True, exist_ok=True)
    compiler, env = engine.lean_environment(project, [], 2)
    proc = cli.run_capture([compiler, '-j2', '--tstack=1000000', '-o', str(build / 'ArchivedMultiplier.olean'), str(source)], archive, env, archive / 'compile.log')
    if proc.returncode: raise RuntimeError('Archived multiplier compilation failed; see compile.log')
    options = cli.parser().parse_args(['audit', str(project), '--modules', 'ArchivedMultiplier', '--extra-path', str(build), '--out', str(out / 'PacSat-archive'), '--jobs', '2'])
    summary = cli.audit(options)
    row = next(r for r in summary['theorems'] if r['theorem'] == 'Amulet.is_multiplier')
    record = {'project': 'PacSat archived multiplier', 'theorems': len(summary['theorems']), 'counts': summary['counts'],
              'profiles': summary['profiles'], 'crosschecks': summary['crosschecks'], 'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
              'passed': len(summary['theorems']) == 1 and row['category'] == 'native_decide' and row['profile'] == 'C2'}
    records.append(record)
    combined = {k: records[2]['counts'][k] + record['counts'][k] for k in record['counts']}
    with (root / 'audit/trust/summary.csv').open() as fh:
        historical = next(r for r in csv.DictReader(fh) if r['project'] == 'kaufmann_saccomani' and r['kind'] == 'documented')
    expected = {k: int(historical[k]) for k in combined}
    result = {'passed': all(r['passed'] for r in records) and combined == expected, 'results': records,
              'PacSat_combined_counts': combined, 'PacSat_historical_counts': expected, 'PacSat_combined_match': combined == expected,
              'table3_comparison': {'LambdaHDL': {'theorems': 304, 'all_profiles': 'C3/T'}, 'HDLean': {'theorems': 880, 'all_profiles': 'C3/T'},
                                    'PacSat': {'theorems': sum(r['theorems'] for r in records[2:]), 'all_profiles': 'C2-C3/A', 'headline_profile': 'C2/A'}},
              'boundary_note': 'M/T/A copied from the paper; the audit does not infer a boundary.',
              'table3_sha256': hashlib.sha256((root / 'paper/tables/audit_summary.tex').read_bytes()).hexdigest()}
    cli.dump(out / 'comparison.json', result)
    print(json.dumps(result, indent=2))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
