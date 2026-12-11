"""Portable command line interface; standard library only, Python 3.6 compatible."""
import argparse
import collections
import csv
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import time

from . import __version__
from . import engine as E

TYPE_TEMPLATE = r'''
open Lean Meta
#eval show MetaM Unit from do
  let env ← getEnv
  let wanted : Array String := #[WANTED]
  let mut out := ""
  for target in wanted do
    let found := env.constants.toList.find? (fun p => p.1.toString == target)
    let mut kind := "unknown"
    if let some (_, ci) := found then
      try
        if ← isProp ci.type then
          kind := "proposition"
        else
          -- Only a closed, kernel-checked inhabitant of the entire axiom type
          -- justifies treating an uninterpreted constant as harmless.
          let instType := mkApp (mkConst ``Inhabited [← getLevel ci.type]) ci.type
          let inst ← synthInstance instType
          let mut safe := !(inst.hasMVar || inst.hasFVar)
          for c in inst.getUsedConstants do
            for ax in (← Lean.collectAxioms c) do
              if !([`propext, `Classical.choice, `Quot.sound].contains ax) then safe := false
          if safe then
            kind := "inhabited"
          else
            kind := "arbitrary_sort"
      catch _ => kind := "arbitrary_sort"
    out := out ++ target ++ "\t" ++ kind ++ "\n"
  IO.FS.writeFile OUTPUT out
'''


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(3, 'lean-trust-audit: ' + message + '\n')


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')


def select(args):
    scope = args.project.resolve()
    if not scope.is_dir():
        raise ValueError('Project directory does not exist')
    extra = [(p if p.is_absolute() else scope / p).resolve() for p in args.extra_path]
    build = scope / '.lake/build/lib/lean'
    if args.modules:
        modules = sorted(set(E.clean_module(m) for m in args.modules))
    else:
        roots = E.library_roots(scope, args.lib)
        modules = sorted(E.clean_module(p.relative_to(build).with_suffix('').as_posix().replace('/', '.'))
                         for p in build.rglob('*.olean')
                         if any(p.relative_to(build).with_suffix('').as_posix().replace('/', '.') == r or
                                p.relative_to(build).with_suffix('').as_posix().replace('/', '.').startswith(r + '.')
                                for r in roots))
    if not modules:
        raise ValueError('No built modules selected')
    missing = [m for m in modules if not any((p / (m.replace('.', '/') + '.olean')).is_file()
                                            for p in [build] + extra)]
    if missing:
        raise ValueError('Selected modules have no own olean: ' + ', '.join(missing))
    compiler, env = E.lean_environment(scope, extra, args.jobs)
    if args.lean_cc:
        env['LEAN_CC'] = args.lean_cc
    return scope, extra, modules, compiler, env


def axiom_types(rows, batches, scope, out, compiler, env, jobs):
    result = {}
    for i, batch in enumerate(batches):
        wanted = sorted(set(a for r in rows if r['module'] in batch['modules'] for a in r['custom']))
        if not wanted:
            continue
        dest = out / ('axiom-types-' + str(i) + '.tsv')
        if dest.exists():
            dest.unlink()
        src = 'import Lean\n' + '\n'.join('import ' + E.quote_mod(m) for m in batch['modules']) + '\n'
        src += TYPE_TEMPLATE.replace('WANTED', ', '.join(json.dumps(a) for a in wanted)).replace('OUTPUT', json.dumps(str(dest)))
        proc = E.run_lean(src, 'axiom-types-' + str(i), scope, out, compiler, env, jobs)
        if proc.returncode or not dest.exists():
            raise RuntimeError('Axiom type analysis failed; see axiom-types-{}.log'.format(i))
        # Keep batch-local identities: incompatible imports can reuse an axiom name.
        types = dict(line.split('\t') for line in dest.read_text().splitlines())
        for row in rows:
            if row['module'] in batch['modules']:
                for ax in row['custom']:
                    result[(row['module'], ax)] = types.get(ax, 'unknown')
    return result


def apply_profiles(rows, types, native, proved=()):
    bytheorem = collections.defaultdict(list)
    for finding in native:
        for dep in finding['dependents']:
            bytheorem[(dep['module'], dep['theorem'])].append(finding)
    for row in rows:
        row['category'] = row['class']
        row['axiom_types'] = {a: types.get((row['module'], a), 'unknown') for a in row['custom']}
        row['uninterpreted_constants'] = sorted(a for a, k in row['axiom_types'].items() if k == 'inhabited')
        row['unproved_axioms'] = sorted(a for a, k in row['axiom_types'].items() if k != 'inhabited')
        findings = bytheorem[(row['module'], row['theorem'])]
        row['native_overrides'] = sorted(set(c for f in findings for c in f['constants']))
        row['unproved_overrides'] = sorted(set(row['native_overrides']) - set(proved))
        row['native_unresolved'] = any(f['status'] != 'resolved' for f in findings)
        native_used = any(a in ('Lean.ofReduceBool', 'Lean.trustCompiler') or '._native.' in a for a in row['axioms'])
        if row['category'] in ('sorry', 'kernel_skipped') or row['unproved_axioms']:
            row['profile'] = 'C0'
        elif native_used:
            # Missing code-cone evidence is never advertised as compiler/runtime only.
            row['profile'] = 'C1' if row['unproved_overrides'] or row['native_unresolved'] else 'C2'
        else:
            row['profile'] = 'C3'


def audit(args):
    start = time.monotonic()
    scope, extra, modules, compiler, env = select(args)
    out = args.out.resolve()
    if out == scope:
        raise ValueError('--out must be separate from PROJECT')
    out.mkdir(parents=True, exist_ok=True)
    for name in ('summary.json', 'summary.md', 'theorems.tsv', 'source_scan.json', 'error.json'):
        p = out / name
        if p.exists():
            p.unlink()
    documented = set(E.clean_module(m) for m in args.documented) if args.documented is not None else set(modules)
    if documented - set(modules):
        raise ValueError('--documented contains unselected modules')
    files = E.own_sources(scope, out)
    sources = E.source_map(scope, modules, files, extra)
    raw, batches, moves = E.audit_batches(scope, modules, documented, sources, out, compiler, env, args.jobs)
    rows, excluded = E.classify_rows(raw, sources)
    cross = {'count': sum(b['crosschecks'] for b in batches), 'mismatches': sum(b['mismatches'] for b in batches)}
    if cross['mismatches']:
        raise RuntimeError('Axiom closure disagrees with Lean.collectAxioms')
    native = E.native_check(rows, batches, scope, out, compiler, env, args.jobs)
    types = axiom_types(rows, batches, scope, out, compiler, env, args.jobs)
    apply_profiles(rows, types, native, args.proved_override)
    scan = E.source_scan(files)
    for finding in scan['files']:
        finding['file'] = str(Path(finding['file']).relative_to(scope))
    summary = {'schema_version': 1, 'tool_version': __version__, 'project': scope.name, 'project_key': hashlib.sha256(str(scope).encode()).hexdigest(),
               'toolchain': (scope / 'lean-toolchain').read_text().strip(),
               'modules': modules, 'documented_modules': sorted(documented),
               'counts': E.counts(rows), 'profiles': dict(collections.Counter(r['profile'] for r in rows)),
               'counts_by_kind': {k: E.counts([r for r in rows if r['kind'] == k]) for k in ('documented', 'supplemental')},
               'counts_by_module': {m: E.counts([r for r in rows if r['module'] == m]) for m in modules},
               'crosschecks': cross, 'generated_excluded': excluded, 'batches': batches,
               'import_conflict_splits': moves, 'native_impl_findings': native,
               'proved_overrides': args.proved_override, 'theorems': rows,
               'missing_sources': [m for m, f in sources.items() if f is None],
               'source_scan': scan, 'runtime_seconds': round(time.monotonic() - start, 3)}
    with (out / 'theorems.tsv').open('w', newline='') as fh:
        columns = ['theorem', 'module', 'kind', 'category', 'profile', 'axioms', 'uninterpreted_constants', 'unproved_axioms', 'native_overrides', 'native_unresolved']
        writer = csv.writer(fh, delimiter='\t'); writer.writerow(columns)
        for row in rows:
            writer.writerow([','.join(row[k]) if isinstance(row[k], list) else row[k] for k in columns])
    dump(out / 'source_scan.json', scan)
    dump(out / 'summary.json', summary)
    lines = ['# Lean Proof Trust Profile audit', '', '{} theorems in {} modules.'.format(len(rows), len(modules)),
             '', 'Profiles: ' + ', '.join('{}={}'.format(k, v) for k, v in sorted(summary['profiles'].items())),
             'Descriptive categories: ' + ', '.join('{}={}'.format(k, v) for k, v in summary['counts'].items()),
             'Closure cross-checks: {}; mismatches: {}.'.format(cross['count'], cross['mismatches']), '',
             '| Theorem | Profile | Nonstandard axioms | Native replacements |', '| --- | --- | --- | --- |']
    for r in rows:
        if r['profile'] != 'C3' or r['custom']:
            lines.append('| {} | {} | {} | {}{} |'.format(r['theorem'], r['profile'], ', '.join(r['custom']), ', '.join(r['native_overrides']), ' (unresolved)' if r['native_unresolved'] else ''))
    lines += ['', 'Built declarations only; source scan is lexical. Replay is a separate operation. Boundary M/T/A needs human judgment.',
              'Missing source mappings: {}. Proved overrides are user assertions, not verified equality proofs.'.format(', '.join(summary['missing_sources']) or 'none')]
    (out / 'summary.md').write_text('\n'.join(lines) + '\n')
    print(json.dumps({'counts': summary['counts'], 'profiles': summary['profiles'], 'crosschecks': cross}), flush=True)
    return summary


def run_capture(command, cwd, env, log):
    proc = subprocess.run(command, cwd=str(cwd), env=env, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, universal_newlines=True, timeout=7200,
                          preexec_fn=E.unlimited_stack if E.resource is not None else None)
    log.write_text(proc.stdout)
    return proc


def replay(args, force_adapter=False):
    scope, extra, modules, compiler, env = select(args)
    out = args.out.resolve()
    if out == scope:
        raise ValueError('--out must be separate from PROJECT')
    out.mkdir(parents=True, exist_ok=True)
    checker = Path(compiler).parent / 'leanchecker'
    use_checker = checker.is_file() and not force_adapter
    resource_dir = Path(__file__).parent / 'resources'
    adapter = resource_dir / 'Replay.lean'
    result = {'schema_version': 1, 'backend': 'leanchecker' if use_checker else 'adapter',
              'adapter_sha256': hashlib.sha256(adapter.read_bytes()).hexdigest(), 'modules': [], 'self_test': None,
              'scope': 'Each selected module is replayed against imported dependencies; dependencies are trusted unless separately selected. Unsafe/partial code and native execution are outside kernel replay.'}

    def check(mod, directory, current_env, log):
        command = ([str(checker), '-j' + str(args.jobs), mod] if use_checker else
                   [compiler, '-j' + str(args.jobs), '--run', str(adapter), mod])
        return run_capture(command, directory, current_env, log)

    if args.self_test:
        # Temporary fixtures never modify the audited project or installed toolchain.
        with tempfile.TemporaryDirectory(prefix='replay-self-test-', dir=str(out)) as tmp:
            directory = Path(tmp)
            testenv = dict(env)
            testenv['LEAN_PATH'] = str(directory)
            tests = {}
            for name in ('Good', 'Bad'):
                source = directory / (name + '.lean')
                source.write_text((resource_dir / (name + '.lean')).read_text())
                build = run_capture([compiler, '-j' + str(args.jobs), '-o', str(directory / (name + '.olean')), str(source)], directory, testenv, out / ('self-test-' + name + '-build.log'))
                if build.returncode:
                    tests[name] = {'built': False, 'valid': False}
                else:
                    proc = check(name, directory, testenv, out / ('self-test-' + name + '.log'))
                    tests[name] = {'built': True, 'exit_code': proc.returncode,
                                   'valid': proc.returncode == 0 if name == 'Good' else proc.returncode != 0 and ('bad' in proc.stdout and ('kernel' in proc.stdout.lower() or 'type mismatch' in proc.stdout.lower()))}
            result['self_test'] = tests
            if not all(t['valid'] for t in tests.values()):
                result['modules'] = [{'module': m, 'status': 'not-run', 'reason': 'backend self-test failed'} for m in modules]
                dump(out / 'replay.json', result)
                return result
    for i, mod in enumerate(modules):
        try:
            proc = check(mod, scope, env, out / ('replay-' + str(i) + '.log'))
            result['modules'].append({'module': mod, 'status': 'passed' if proc.returncode == 0 else 'failed', 'exit_code': proc.returncode})
        except (OSError, subprocess.TimeoutExpired) as exc:
            result['modules'].append({'module': mod, 'status': 'not-run', 'reason': str(exc)})
    dump(out / 'replay.json', result)
    print(json.dumps(result), flush=True)
    return result


def replay_ok(result):
    return bool(result['modules']) and all(r['status'] == 'passed' for r in result['modules'])


def policy(summary, threshold, allowed):
    rejected = []
    limit = int(threshold[1])
    for row in summary['theorems']:
        profile = row['profile']
        if profile == 'C0' and row['category'] not in ('sorry', 'kernel_skipped') and row['unproved_axioms'] and set(row['unproved_axioms']) <= set(allowed):
            profile = 'C1' if row['unproved_overrides'] or row['native_unresolved'] else 'C2' if any(a in ('Lean.ofReduceBool', 'Lean.trustCompiler') or '._native.' in a for a in row['axioms']) else 'C3'
        if int(profile[1]) <= limit:
            rejected.append(row['theorem'])
    return rejected


def tex_escape(s):
    replacements = {'\\': r'\textbackslash{}', '&': r'\&', '%': r'\%', '$': r'\$', '#': r'\#', '_': r'\_', '{': r'\{', '}': r'\}', '~': r'\textasciitilde{}', '^': r'\textasciicircum{}'}
    return ''.join(replacements.get(c, c) for c in s)


def statement(args):
    cached = args.out / 'summary.json'
    # Recompute unless a matching audit exists. Cache use is explicit evidence reuse,
    # not a freshness assertion about source or binary hashes.
    summary = json.loads(cached.read_text()) if cached.exists() else None
    key = hashlib.sha256(str(args.project.resolve()).encode()).hexdigest()
    if summary is None or summary.get('project_key') != key:
        summary = audit(args)
    requested = set(args.theorem)
    rows = [r for r in summary['theorems'] if r['theorem'] in requested]
    missing = requested - set(r['theorem'] for r in rows)
    if missing:
        summary = audit(args)
        rows = [r for r in summary['theorems'] if r['theorem'] in requested]
        missing = requested - set(r['theorem'] for r in rows)
    if missing:
        raise ValueError('Theorems not found (check --modules): ' + ', '.join(sorted(missing)))
    classes = sorted(set(r['profile'] for r in rows))
    profile = (classes[0] if len(classes) == 1 else classes[0] + '–' + classes[-1]) + '/' + args.boundary
    boundary = {'M': 'Lean model and specification; no claimed hardware link', 'T': 'Lean model and specification; unverified translator/emitter: ' + (args.translator or 'TO BE FILLED'), 'A': 'Artifact bytes; Lean file-format semantics and top-level specification'}[args.boundary]
    modules = sorted(set(r['module'] for r in rows))
    lines = [('Profile', profile), ('Headline theorems and axioms', '; '.join(r['theorem'] + ': [' + ', '.join(a for a in r['axioms'] if not a.startswith('MARK.')) + ']' for r in rows)),
             ('Build + replay command', 'lake build; lean-trust-audit replay ' + shlex.quote(str(args.project)) + ' --modules ' + ' '.join(shlex.quote(m) for m in modules) + ' --self-test'),
             ('Trusted boundary', boundary), ('Scope caveat', args.scope or 'TO BE FILLED: describe claimed behavior and excluded effects')]
    if args.format == 'tex':
        return '\n'.join(r'\textbf{' + tex_escape(k) + ':} ' + tex_escape(v) + r'\\' for k, v in lines)
    return '\n'.join('**' + k + ':** ' + v for k, v in lines)


def parser():
    p = Parser(description='Audit built Lake projects without rebuilding or downloading toolchains.')
    p.add_argument('--version', action='version', version=__version__)
    sub = p.add_subparsers(dest='command')
    for command in ('audit', 'replay', 'statement', 'ci'):
        q = sub.add_parser(command)
        q.add_argument('project', type=Path)
        group = q.add_mutually_exclusive_group()
        group.add_argument('--modules', nargs='+')
        group.add_argument('--lib', nargs='+')
        q.add_argument('--documented', nargs='*', help='Documented modules; an empty list marks all selected modules supplemental')
        q.add_argument('--extra-path', nargs='+', default=[], type=Path)
        q.add_argument('--out', type=Path, default=Path('lean-trust-audit-out'))
        q.add_argument('--jobs', type=int, choices=range(1, 17), default=1)
        q.add_argument('--lean-cc')
        q.add_argument('--proved-override', action='append', default=[], metavar='NAME')
        if command in ('replay', 'ci'):
            q.add_argument('--self-test', action='store_true', help='Validate replay backend accepts Good and rejects Bad')
        if command == 'ci':
            q.add_argument('--replay', action='store_true')
            q.add_argument('--require-replay', action='store_true')
            q.add_argument('--fail-on', choices=['C0', 'C1', 'C2'], default='C0')
            q.add_argument('--allow-axiom', action='append', default=[])
        if command == 'statement':
            q.add_argument('--theorem', nargs='+', action='append', required=True)
            q.add_argument('--boundary', choices=['M', 'T', 'A'], required=True)
            q.add_argument('--translator')
            q.add_argument('--scope')
            q.add_argument('--format', choices=['md', 'tex'], default='md')
    return p


def main(argv=None):
    p = parser()
    args = p.parse_args(argv)
    if not args.command:
        p.print_help(); return 3
    try:
        if args.command == 'statement':
            args.theorem = [n for group in args.theorem for n in group]
            # Keep the statement on stdout exactly five lines even on a fresh audit.
            import contextlib
            with contextlib.redirect_stdout(sys.stderr):
                value = statement(args)
            print(value); return 0
        if args.command == 'replay':
            return 0 if replay_ok(replay(args)) else 1
        summary = audit(args)
        if args.command == 'audit':
            return 0
        rejected = policy(summary, args.fail_on, args.allow_axiom)
        if args.replay or args.require_replay:
            result = replay(args)
            if not replay_ok(result):
                return 1
        if rejected:
            print('Policy rejected {} theorem(s): {}'.format(len(rejected), ', '.join(rejected)), file=sys.stderr)
            return 1
        return 0
    except Exception as exc:
        print('lean-trust-audit: ' + str(exc), file=sys.stderr)
        if args.out.resolve() != args.project.resolve():
            args.out.mkdir(parents=True, exist_ok=True)
            for name in ('summary.json', 'summary.md', 'theorems.tsv', 'source_scan.json'):
                target = args.out / name
                if target.exists():
                    target.unlink()
            dump(args.out / 'error.json', {'error': str(exc), 'exit_code': 3})
        return 3
