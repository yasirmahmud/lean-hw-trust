#!/usr/bin/env python3
"""Read-only audit of built Lean modules. Python 3.6+, standard library only."""
import argparse
import collections
import csv
import json
import os
from pathlib import Path
import re
import resource
import subprocess
import sys
import time

LEAN_TEMPLATE = r'''import Lean
{imports}
open Lean

partial def axVisit (env : Environment) (c : Name) : StateM (Std.HashMap Name (Array Name)) (Array Name) := do
  if let some r := (← get).get? c then return r
  modify fun m => m.insert c #[]
  let mut acc : Array Name := #[]
  if (`Std.Tactic.BVDecide).isPrefixOf c then acc := acc.push `MARK.bv_decide
  -- project-level (non-core) constants whose compiled code is replaced: matters only for native evaluation
  if (Lean.Compiler.getImplementedBy? env c).isSome || Lean.isExtern env c then
    let core := match env.getModuleIdxFor? c with
      | some i => let m := env.header.moduleNames[i.toNat]!
                  [`Init, `Std, `Lean, `Mathlib, `Batteries, `Aesop, `Qq, `Plausible, `ProofWidgets, `Lake].any (·.isPrefixOf m)
      | none => true
    if !core then acc := acc.push (`MARK.impl ++ c)
  match env.find? c with
  | none => pure ()
  | some ci =>
    if ci matches .axiomInfo _ then acc := acc.push c
    let mut deps := ci.type.getUsedConstants
    match ci with
    | .thmInfo v => deps := deps ++ v.value.getUsedConstants
    | .defnInfo v => deps := deps ++ v.value.getUsedConstants
    | .opaqueInfo v => deps := deps ++ v.value.getUsedConstants
    | _ => pure ()
    if let .inductInfo iv := ci then deps := deps ++ iv.ctors.toArray
    for d in deps do
      for a in (← axVisit env d) do
        if !acc.contains a then acc := acc.push a
  modify fun m => m.insert c acc
  return acc

def auditMods : Array (Name × String) := #[{mods}]

#eval show CoreM Unit from do
  let env ← getEnv
  let mut st : Std.HashMap Name (Array Name) := {{}}
  let mut out : String := ""
  let mut n := 0
  let mut checked := 0
  let mut mismatch := 0
  for (m, kind) in auditMods do
    let some idx := env.getModuleIdx? m | continue
    for (c, ci) in env.constants.map₁.toList do
      if c.isInternal then continue
      if !(ci matches .thmInfo _) then continue
      if env.getModuleIdxFor? c != some idx then continue
      let (axs, st') := (axVisit env c).run st
      st := st'
      n := n + 1
      if n % 25 == 1 then
        let ref ← Lean.collectAxioms c
        let mine := axs.filter (fun a => !(`MARK).isPrefixOf a)
        checked := checked + 1
        if !(ref.all mine.contains && mine.all ref.contains) then
          mismatch := mismatch + 1
          IO.println s!"MISMATCH {{c}} mine={{mine}} ref={{ref}}"
      out := out ++ s!"{{c}}\t{{m}}\t{{kind}}\t" ++ ",".intercalate (axs.toList.map toString) ++ "\n"
  IO.FS.writeFile "{tsv}" out
  IO.println s!"AUDITED {{n}} theorems; crosschecked {{checked}} vs collectAxioms; mismatches {{mismatch}}"
'''

# Modules compiled outside Lake (`lean -o`) by a project's documented reproduction script.
# LeanHardware: case_cpu/memory/scripts/replay.py (README "Reproduction") compiles these dirs with this LEAN_PATH.

def quote_mod(m):
    return '.'.join(p if re.fullmatch(r'[A-Za-z_][A-Za-z0-9_\']*', p) else '«' + p + '»' for p in m.replace('«', '').replace('»', '').split('.'))


CONFLICT = re.compile(r"import (\S+) failed, environment already contains '[^']*' from (\S+)")


STD = {'propext', 'Classical.choice', 'Quot.sound'}

GEN = re.compile(r'\.(sizeOf_spec|inj|injEq|eq_[0-9]+|eq_def|eq_unfold|induct|mutual_induct|ext_iff|'
                 r'brecOn_eq|binductionOn_eq|fun_cases|induct_unfolding|noConfusion\w*|ctorIdx\w*|_simp_\w+)$')

CLASSES = ['kernel', 'bv_decide', 'native_decide', 'custom_axiom', 'kernel_skipped', 'sorry']
# `set_option debug.skipKernelTC true` adds a declaration without kernel type checking: invisible to #print axioms.

SKIP_IN = re.compile(r'set_option\s+debug\.skipKernelTC\s+true\s+in\s+(?:/--.*?-/\s*)?(?:@\[[^\]]*\]\s*)?'
                     r'(?:private\s+|protected\s+)*(?:theorem|lemma)\s+(\S+)', re.S)

SKIP_FILE = re.compile(r'(?m)^\s*set_option\s+debug\.skipKernelTC\s+true\s*$')

def classify(axs):
    s = set(a for a in axs if a)
    nat = any('._native.native_decide.ax' in a for a in s)
    bv = any('._native.bv_decide.ax' in a for a in s)
    orb = 'Lean.ofReduceBool' in s
    mark = 'MARK.bv_decide' in s
    if orb:
        if mark: bv = True
        else: nat = True
    custom = sorted(a for a in s if a not in STD and a not in ('sorryAx', 'Lean.ofReduceBool', 'Lean.trustCompiler')
                    and '._native.' not in a and not a.startswith('MARK.'))
    if 'sorryAx' in s: return 'sorry', custom, nat and bv
    if custom: return 'custom_axiom', custom, nat and bv
    if nat: return 'native_decide', custom, bv
    if bv: return 'bv_decide', custom, False
    return 'kernel', custom, False


PATTERNS = {
    'axiom_decl':      r'(?m)^\s*(?:private\s+|protected\s+|noncomputable\s+)*axiom\s+\S+',
    'extern_attr':     r'@\[\s*(?:[^\]]*,\s*)?extern\b',
    'implemented_by':  r'\bimplemented_by\b',
    'unsafe_decl':     r'(?m)^\s*(?:@\[[^\]]*\]\s*)?(?:private\s+|protected\s+)*unsafe\s+(?:def|instance|axiom|opaque)\b',
    'sorry':           r'\bsorry\b',
    'admit':           r'\badmit\b',
    'native_decide':   r'\bnative_decide\b',
    'decide_native':   r'decide\s*\+\s*native|\bdecide\s+\(\s*config\s*:=\s*\{\s*native\s*:=\s*true',
    'bv_decide':       r'\bbv_decide\b',
    'ofReduceBool':    r'\bofReduceBool\b',
    'maxHeartbeats_0': r'maxHeartbeats\s+0\b',
    'debug_skipKernelTC': r'debug\.skipKernelTC',
}


def strip_comments(s):
    out, i, depth, n = [], 0, 0, len(s)
    while i < n:
        if s.startswith('/-', i):
            out.append('  '); depth += 1; i += 2; continue
        if depth and s.startswith('-/', i):
            out.append('  '); depth -= 1; i += 2; continue
        if depth:
            out.append('\n' if s[i] == '\n' else ' ')
            i += 1; continue
        if s.startswith('--', i):
            j = s.find('\n', i); i = n if j < 0 else j; continue
        if s[i] == '"':  # skip string literals
            j = i + 1
            while j < n and s[j] != '"':
                j += 2 if s[j] == '\\' else 1
            out.append('""' + '\n' * s[i:j + 1].count('\n')); i = j + 1; continue
        out.append(s[i]); i += 1
    return ''.join(out)



def clean_module(value):
    value = value.replace('«', '').replace('»', '')
    if not value or any(not re.match(r"^[\w'\-]+$", p, re.UNICODE) for p in value.split('.')):
        raise ValueError('Unsupported module name: ' + repr(value))
    return value


def own_sources(scope, output=None):
    """Never descend into dependencies or generated build trees."""
    files = []
    for directory, dirs, names in os.walk(str(scope), followlinks=False):
        dirs[:] = sorted(d for d in dirs if not d.startswith('.') and
                         not (Path(directory) / d).is_symlink() and
                         (output is None or (Path(directory) / d).resolve() != output))
        for name in sorted(names):
            f = Path(directory) / name
            if name.endswith('.lean') and not f.is_symlink():
                files.append(f)
    return files


def library_roots(scope, libraries=None):
    """Read literal Lake declarations as data, without evaluating lakefile.lean."""
    toml = scope / 'lakefile.toml'
    lean = scope / 'lakefile.lean'
    config = {}
    if toml.exists():
        txt = toml.read_text(errors='replace')
        for block in re.split(r'(?m)^\s*\[\[lean_lib\]\]\s*$', txt)[1:]:
            block = re.split(r'(?m)^\s*\[', block)[0]
            name = re.search(r'(?m)^\s*name\s*=\s*"([^"]+)"', block)
            explicit = re.search(r'(?m)^\s*roots\s*=\s*\[([^\]]*)\]', block)
            if name:
                config[clean_module(name.group(1))] = (re.findall(r'"([^"]+)"', explicit.group(1))
                                                       if explicit else [name.group(1)])
    elif lean.exists():
        txt = strip_comments(lean.read_text(errors='replace'))
        for match in re.finditer(r'\blean_lib\s+(«[^»]+»|[\w\'.]+)(.*?)(?=\blean_(?:lib|exe)\b|\Z)', txt, re.S):
            explicit = re.search(r'\broots\s*:=\s*#\[([^\]]*)\]', match.group(2))
            config[clean_module(match.group(1))] = (re.findall(r'`(«[^»]+»|[\w\'.]+)', explicit.group(1))
                                                   if explicit else [match.group(1)])
    if libraries:
        roots = [root for name in libraries for root in config.get(clean_module(name), [name])]
    else:
        roots = [root for values in config.values() for root in values]
    if not roots:
        raise ValueError('No literal lean_lib roots found; use --modules or --lib explicitly')
    return sorted(set(clean_module(x) for x in roots))


def source_map(scope, modules, files, extra):
    result = {}
    for mod in modules:
        rel = mod.replace('.', '/') + '.lean'
        candidates = [scope / rel] + [p / rel for p in extra]
        candidates += [f for f in files if f.as_posix().endswith('/' + rel)]
        result[mod] = next((f for f in candidates if f.is_file()), None)
    return result


def lean_environment(scope, extra, jobs):
    env = dict(os.environ)
    env['PATH'] = str(Path.home() / '.elan/bin') + ':' + env.get('PATH', '')
    wrapper = Path(__file__).resolve().parents[1] / 'bin/lean-cc-wrap'
    if wrapper.exists():
        env['LEAN_CC'] = str(wrapper)
    env['LEAN_AR'] = '/usr/bin/ar'
    env['LEAN_NUM_THREADS'] = str(jobs)
    # Invoke elan's installed toolchain, never its downloader or Lake's evaluator.
    pin = (scope / 'lean-toolchain').read_text().strip()
    names = [pin]
    # elan installs `leanprover/lean4:nightly-*` from the leanprover/lean4-nightly repository.
    nightly = re.match(r'^leanprover/lean4:(nightly-.+)$', pin)
    if nightly:
        names.append('leanprover/lean4-nightly:' + nightly.group(1))
    elan = Path(env.get('ELAN_HOME', str(Path.home() / '.elan')))
    compiler = next((c for c in (elan / 'toolchains' / n.replace('/', '--').replace(':', '---') / 'bin/lean' for n in names)
                     if c.is_file()), None)
    if compiler is None:
        raise ValueError('Pinned toolchain is not installed: ' + pin)
    paths = list(extra) + [scope / '.lake/build/lib/lean']
    manifest = scope / 'lake-manifest.json'
    if manifest.exists():
        data = json.loads(manifest.read_text())
        packages_dir = scope / data.get('packagesDir', '.lake/packages')
        for package in data.get('packages', []):
            if package.get('type') == 'path':
                directory = scope / package['dir']
            else:
                directory = packages_dir / package['name'].replace('«', '').replace('»', '')
            if package.get('subDir'):
                directory = directory / package['subDir']
            paths.append(directory / '.lake/build/lib/lean')
    if env.get('LEAN_PATH'):
        paths.extend(Path(p) for p in env['LEAN_PATH'].split(os.pathsep) if p)
    env['LEAN_PATH'] = os.pathsep.join(str(p.resolve()) for p in paths)
    return str(compiler), env


def unlimited_stack():
    resource.setrlimit(resource.RLIMIT_STACK, (resource.RLIM_INFINITY, resource.RLIM_INFINITY))


def run_lean(src, stem, scope, out, compiler, env, jobs):
    lf = out / (stem + '.lean')
    lf.write_text(src)
    proc = subprocess.run([compiler, '-j' + str(jobs), '--tstack=1000000', str(lf)],
                          cwd=str(scope), env=env, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, universal_newlines=True,
                          preexec_fn=unlimited_stack, timeout=7200)
    (out / (stem + '.log')).write_text(proc.stdout)
    return proc


def audit_batches(scope, modules, documented, sources, out, compiler, env, jobs):
    graph = {}
    for m, f in sources.items():
        graph[m] = set()
        if f:
            txt = strip_comments(f.read_text(errors='replace'))
            for line in re.findall(r'(?m)^\s*(?:(?:public|private|meta)\s+)*import\s+(?:all\s+)?([^\n]+)', txt):
                graph[m].update(x.replace('«', '').replace('»', '') for x in line.split())

    def depends(mod, bad, seen):
        if mod == bad:
            return True
        if mod in seen:
            return False
        seen.add(mod)
        return any(depends(d, bad, seen) for d in graph.get(mod, []))

    batches, records, rows, moves = [modules], [], [], []
    i = 0
    while i < len(batches):
        stem = 'closure-batch-' + str(i)
        tsv = out / (stem + '.tsv')
        if tsv.exists():
            tsv.unlink()
        src = LEAN_TEMPLATE.format(
            imports='\n'.join('import ' + quote_mod(m) for m in batches[i]),
            mods=', '.join('(`' + quote_mod(m) + ', "' +
                           ('documented' if m in documented else 'supplemental') + '")' for m in batches[i]),
            tsv=json.dumps(str(tsv), ensure_ascii=False)[1:-1])
        proc = run_lean(src, stem, scope, out, compiler, env, jobs)
        conflict = CONFLICT.search(proc.stdout)
        if proc.returncode and conflict:
            bad = clean_module(conflict.group(1))
            hit = [m for m in batches[i] if depends(m, bad, set())]
            # A conservative bisection handles source paths/import syntax we could not resolve.
            if not hit or len(hit) == len(batches[i]):
                hit = batches[i][len(batches[i]) // 2:]
            if len(batches[i]) > 1 and len(moves) < 200:
                batches[i] = [m for m in batches[i] if m not in hit]
                batches.insert(i + 1, hit)
                moves.append({'import': bad, 'other': conflict.group(2), 'moved': hit})
                continue
        if proc.returncode or not tsv.exists():
            raise RuntimeError('Lean audit failed; see ' + str(out / (stem + '.log')))
        cross = re.search(r'AUDITED (\d+) theorems; crosschecked (\d+) vs collectAxioms; mismatches (\d+)', proc.stdout)
        if not cross:
            raise RuntimeError('Missing audit completion marker: ' + stem)
        records.append({'modules': batches[i], 'crosschecks': int(cross.group(2)),
                        'mismatches': int(cross.group(3)), 'stem': stem})
        for row in csv.reader(tsv.read_text().splitlines(), delimiter='\t'):
            if len(row) != 4:
                raise RuntimeError('Malformed Lean output in ' + str(tsv))
            rows.append(row)
        i += 1
    return rows, records, moves


NATIVE_TEMPLATE = r'''
open Lean
partial def nativeClosure (env : Environment) (c : Name) (seen : NameSet) : NameSet := Id.run do
  if seen.contains c then return seen
  let mut s := seen.insert c
  match env.find? c with
  | some (.defnInfo v) => for d in v.value.getUsedConstants ++ v.type.getUsedConstants do s := nativeClosure env d s
  | some (.opaqueInfo v) => for d in v.value.getUsedConstants do s := nativeClosure env d s
  | some ci => for d in ci.type.getUsedConstants do s := nativeClosure env d s
  | none => pure ()
  if let some (.inductInfo iv) := env.find? c then
    for d in iv.ctors do s := nativeClosure env d s
  return s
#eval show CoreM Unit from do
  let env ← getEnv
  let wanted : Array String := #[WANTED]
  let mut out := ""
  for target in wanted do
    -- env lookup preserves numeric/private Name components; no backquoted private literal.
    let found := env.constants.toList.find? (fun p => p.1.toString == target)
    match found with
    | none => out := out ++ target ++ "\tunresolved\t\n"
    | some (ax, _) =>
      let s := nativeClosure env ax {}
      let core := [`Init, `Std, `Lean, `Mathlib, `Batteries, `Aesop, `Qq, `Plausible, `ProofWidgets, `Lake]
      let hits := s.toList.filter fun c =>
        ((Lean.Compiler.getImplementedBy? env c).isSome || Lean.isExtern env c) &&
        (match env.getModuleIdxFor? c with
         | some i => !core.any (·.isPrefixOf env.header.moduleNames[i.toNat]!)
         | none => false)
      out := out ++ target ++ "\tresolved\t" ++ ",".intercalate (hits.map toString) ++ "\n"
  IO.FS.writeFile OUTPUT out
'''


def native_check(rows, batches, scope, out, compiler, env, jobs):
    findings = []
    for i, batch in enumerate(batches):
        wanted = collections.defaultdict(list)
        for row in rows:
            if row['module'] not in batch['modules']:
                continue
            axs = row['axioms']
            if not any(a.startswith('MARK.impl.') for a in axs):
                continue
            aux = [a for a in axs if '._native.' in a]
            for ax in aux:
                wanted[ax].append({'theorem': row['theorem'], 'module': row['module']})
            if not aux and 'Lean.ofReduceBool' in axs:
                findings.append({'axiom': 'Lean.ofReduceBool', 'status': 'unresolved',
                                 'reason': 'No named native auxiliary axiom identifies evaluated code',
                                 'dependents': [{'theorem': row['theorem'], 'module': row['module']}],
                                 'constants': []})
        if not wanted:
            continue
        stem = 'native-batch-' + str(i)
        dest = out / (stem + '.tsv')
        if dest.exists():
            dest.unlink()
        src = 'import Lean\n' + '\n'.join('import ' + quote_mod(m) for m in batch['modules']) + '\n'
        src += NATIVE_TEMPLATE.replace('WANTED', ', '.join(json.dumps(a, ensure_ascii=False) for a in sorted(wanted))).replace('OUTPUT', json.dumps(str(dest), ensure_ascii=False))
        proc = run_lean(src, stem, scope, out, compiler, env, jobs)
        if proc.returncode or not dest.exists():
            raise RuntimeError('Native code check failed; see ' + str(out / (stem + '.log')))
        for line in dest.read_text().splitlines():
            ax, status, hits = line.split('\t')
            findings.append({'axiom': ax, 'status': status, 'constants': hits.split(',') if hits else [],
                             'dependents': wanted[ax]})
    return findings


def classify_rows(raw, sources):
    rows, excluded = [], 0
    skips = {}
    for mod, source in sources.items():
        txt = strip_comments(source.read_text(errors='replace')) if source else ''
        skips[mod] = (bool(SKIP_FILE.search(txt)), set(SKIP_IN.findall(txt)))
    for theorem, mod, kind, ax in raw:
        mod = clean_module(mod)
        if GEN.search(theorem):
            excluded += 1
            continue
        axs = sorted(set(ax.split(',')) - {''})
        cls, custom, mixed = classify(axs)
        whole, names = skips[mod]
        if cls not in ('sorry', 'custom_axiom') and (whole or theorem in names or theorem.split('.')[-1] in names):
            cls = 'kernel_skipped'
        rows.append({'theorem': theorem, 'module': mod, 'kind': kind, 'class': cls,
                     'axioms': axs, 'custom': custom})
    return sorted(rows, key=lambda r: (r['module'], r['theorem'])), excluded


def source_scan(files):
    counts = dict((k, 0) for k in PATTERNS)
    findings = []
    for f in files:
        txt = strip_comments(f.read_text(errors='replace'))
        hits = dict((k, len(re.findall(p, txt))) for k, p in PATTERNS.items())
        for k, n in hits.items():
            counts[k] += n
        if any(hits.values()):
            findings.append({'file': str(f), 'counts': dict((k, n) for k, n in hits.items() if n)})
    return {'lean_files': len(files), 'counts': counts, 'files': findings}


def counts(rows):
    c = collections.Counter(r['class'] for r in rows)
    return dict((k, c[k]) for k in CLASSES)


def write_outputs(out, summary, rows):
    with (out / 'theorems.tsv').open('w', newline='') as fh:
        writer = csv.writer(fh, delimiter='\t')
        writer.writerow(['theorem', 'module', 'kind', 'class', 'axioms'])
        for row in rows:
            writer.writerow([row['theorem'], row['module'], row['kind'], row['class'], ','.join(row['axioms'])])
    (out / 'summary.json').write_text(json.dumps(summary, indent=2, sort_keys=True) + '\n')
    lines = ['# Lean hardware trust audit', '',
             '{} theorems in {} built modules; {:.1f}s; exit {}.'.format(len(rows), len(summary['modules']), summary['runtime_seconds'], summary['exit_code']),
             'Counts: ' + ', '.join('{} {}'.format(n, k) for k, n in summary['counts'].items()) + '.',
             'Cross-checks: {}; mismatches: {}. Generated lemmas excluded: {}.'.format(summary['crosschecks']['count'], summary['crosschecks']['mismatches'], summary['generated_excluded']), '',
             'Non-kernel findings (all affected modules; theorem details in theorems.tsv):', '']
    for cls in CLASSES:
        if cls == 'kernel':
            continue
        bymod = collections.Counter(r['module'] for r in rows if r['class'] == cls)
        if bymod:
            lines.append('- **{}**: {}'.format(cls, '; '.join('{} ({})'.format(m, n) for m, n in sorted(bymod.items()))))
    for ax, dependents in sorted(summary['custom_axioms'].items()):
        lines.append('- Axiom `{}`: {}.'.format(ax, ', '.join(sorted(set(d['module'] for d in dependents)))))
    native_groups = collections.defaultdict(list)
    for finding in summary['native_impl_findings']:
        native_groups[(finding['status'], tuple(finding['constants']))].append(finding)
    for (status, constants), findings in sorted(native_groups.items()):
        modules = sorted(set(d['module'] for f in findings for d in f['dependents']))
        lines.append('- Native code check: {} auxiliary/use records {}; reached [{}]; modules: {}.'.format(len(findings), status, ', '.join(constants), ', '.join(modules)))
    if not any(r['class'] != 'kernel' for r in rows):
        lines.append('- None.')
    lines += ['', 'Source scan (all own sources, including unbuilt): ' + ', '.join('{}={}'.format(k, v) for k, v in sorted(summary['source_scan']['counts'].items()) if v) + '.',
              'Scope: built declarations only; generated-name and source-option heuristics apply. Semantic vacuity and unverified front ends are outside this audit. Full evidence: summary.json and batch logs.']
    (out / 'REPORT.md').write_text('\n'.join(lines) + '\n')


class AuditArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(3, 'lean-hw-audit: ' + message + '\n')


def main(argv=None):
    parser = AuditArgumentParser(description=__doc__, epilog='Exit: 0 kernel/bv_decide only; 1 sorry/custom/kernel_skipped; 2 native_decide only; 3 tool error.')
    parser.add_argument('project_dir', type=Path)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--modules', nargs='+')
    group.add_argument('--lib', nargs='+')
    parser.add_argument('--documented', nargs='+', help='Exact documented module names (default: all selected)')
    parser.add_argument('--extra-path', nargs='+', default=[], type=Path)
    parser.add_argument('--out', type=Path, default=Path('lean-hw-audit-out'))
    parser.add_argument('--jobs', type=int, choices=[1, 2], default=1, help='Lean worker threads; one Lean process runs at a time')
    args = parser.parse_args(argv)
    start = time.monotonic()
    out = args.out.resolve()
    output_ready = False
    try:
        scope = args.project_dir.resolve()
        if not scope.is_dir():
            raise ValueError('Project directory does not exist')
        if out == scope:
            raise ValueError('--out must be a separate directory, not PROJECT_DIR itself')
        out.mkdir(parents=True, exist_ok=True)
        output_ready = True
        # Invalidate previous successful public results before starting a new audit.
        for name in ('summary.json', 'theorems.tsv', 'REPORT.md', 'error.json'):
            if (out / name).exists():
                (out / name).unlink()
        extra = [(p if p.is_absolute() else scope / p).resolve() for p in args.extra_path]
        build = scope / '.lake/build/lib/lean'
        if args.modules:
            modules = sorted(set(clean_module(m) for m in args.modules))
        else:
            roots = library_roots(scope, args.lib)
            modules = sorted(clean_module(p.relative_to(build).with_suffix('').as_posix().replace('/', '.')) for p in build.rglob('*.olean')
                             if any(p.relative_to(build).with_suffix('').as_posix().replace('/', '.') == r or
                                    p.relative_to(build).with_suffix('').as_posix().replace('/', '.').startswith(r + '.') for r in roots))
        if not modules:
            raise ValueError('No built modules selected')
        missing = [m for m in modules if not any((p / (m.replace('.', '/') + '.olean')).is_file() for p in [build] + extra)]
        if missing:
            raise ValueError('Selected modules have no own olean: ' + ', '.join(missing))
        documented = set(clean_module(m) for m in args.documented) if args.documented else set(modules)
        if documented - set(modules):
            raise ValueError('--documented contains unselected modules: ' + ', '.join(sorted(documented - set(modules))))
        files = own_sources(scope, out)
        sources = source_map(scope, modules, files, extra)
        compiler, env = lean_environment(scope, extra, args.jobs)
        print('Auditing {} modules in {} (one Lean process at a time)'.format(len(modules), scope), flush=True)
        raw, batches, moves = audit_batches(scope, modules, documented, sources, out, compiler, env, args.jobs)
        rows, excluded = classify_rows(raw, sources)
        native = native_check(rows, batches, scope, out, compiler, env, args.jobs)
        total = counts(rows)
        cross = {'count': sum(b['crosschecks'] for b in batches), 'mismatches': sum(b['mismatches'] for b in batches)}
        custom = collections.defaultdict(list)
        for row in rows:
            for ax in row['custom']:
                custom[ax].append({'theorem': row['theorem'], 'module': row['module']})
        exit_code = 1 if any(total[k] for k in ('sorry', 'custom_axiom', 'kernel_skipped')) else 2 if total['native_decide'] else 0
        if cross['mismatches']:
            exit_code = 3
        summary = {'project': str(scope), 'modules': modules, 'documented_modules': sorted(documented),
                   'counts': total, 'counts_by_module': dict((m, counts([r for r in rows if r['module'] == m])) for m in modules),
                   'counts_by_kind': dict((k, counts([r for r in rows if r['kind'] == k])) for k in ('documented', 'supplemental')),
                   'crosschecks': cross, 'batches': batches, 'import_conflict_splits': moves,
                   'generated_excluded': excluded, 'custom_axioms': dict(custom),
                   'kernel_skipped': [r for r in rows if r['class'] == 'kernel_skipped'],
                   'sorry_theorems': [r for r in rows if r['class'] == 'sorry'],
                   'native_impl_findings': native, 'source_scan': source_scan(files),
                   'missing_sources': [m for m, f in sources.items() if f is None],
                   'runtime_seconds': round(time.monotonic() - start, 3), 'exit_code': exit_code}
        write_outputs(out, summary, rows)
        print(json.dumps({'counts': total, 'runtime_seconds': summary['runtime_seconds'], 'exit_code': exit_code}), flush=True)
        return exit_code
    except Exception as exc:
        print('lean-hw-audit: ' + str(exc), file=sys.stderr)
        if output_ready:
            (out / 'error.json').write_text(json.dumps({'error': str(exc), 'exit_code': 3}) + '\n')
        return 3


if __name__ == '__main__':
    sys.exit(main())
