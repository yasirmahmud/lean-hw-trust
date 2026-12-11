"""Trust audit: transitive axiom closure of every theorem in each project's audited modules.

For each stage-2 scope:
  * modules = stage-2 module list (audit/stage2/<name>.modules.json), keeping only modules whose .olean exists;
  * documented = modules from successful lake target queries, or targets that are module names; the rest are supplemental;
  * generates audit/trust/<name>.lean, which imports those modules and, for every non-internal theorem declared in them,
    computes the memoized transitive set of axioms (via type and value constants, plus inductive constructors).
    A pseudo-axiom MARK.bv_decide is added when the closure reaches any Std.Tactic.BVDecide.* constant
    (bv_decide's verified LRAT checker);
  * runs `lake env lean` in the scope with the project's pinned toolchain and the host workaround env;
  * writes audit/trust/<name>.tsv  (theorem, module, documented|supplemental, axioms...).
"""
import json, os, re, subprocess, sys, time
from pathlib import Path

ROOT = Path(os.environ.get('LHW_ROOT') or Path(__file__).resolve().parents[2])
D2, OUT = ROOT / 'audit/stage2', ROOT / 'audit/trust'
OUT.mkdir(exist_ok=True)
ENV = dict(os.environ, PATH=str(Path.home() / '.elan/bin') + ':' + os.environ['PATH'],
           LEAN_NUM_THREADS='4')
_cc = os.environ.get('LHW_LEAN_CC')  # optional host workaround, see audit/host/lean-cc-wrap
if _cc:
    ENV.update(LEAN_CC=_cc, LEAN_AR=os.environ.get('LHW_LEAN_AR', 'ar'))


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
EXTRA = {'LeanHardware': ['case_cpu/memory/lean', 'case_cpu/bridge', 'case_cpu/lean']}

def quote_mod(m):
    return '.'.join(p if re.fullmatch(r'[A-Za-z_][A-Za-z0-9_\']*', p) else '«' + p + '»' for p in m.replace('«', '').replace('»', '').split('.'))

def olean_exists(scope, mod, name=None):
    rel = Path(*mod.replace('«', '').replace('»', '').split('.')).with_suffix('.olean')
    if any((scope / d / rel).exists() for d in EXTRA.get(name, [])):
        return 'extra'
    for lib in scope.glob('**/.lake/build/lib/lean'):
        if '/.lake/packages/' in str(lib):
            continue
        if (lib / rel).exists():
            return True
    return False

def plan_modules(plan):
    meta = json.loads((D2 / (plan['name'] + '.modules.json')).read_text())
    documented = set(plan.get('targets', []))
    for q in meta['queries']:
        if q['exit'] == 0:
            documented.update(q['modules'])
    if not meta['queries']:  # no lake query recorded: a target library covers its root module and submodules
        documented.update(m for m in meta['modules'] for t in plan.get('targets', []) if m.startswith(t + '.'))
    extra = {f.stem for d in EXTRA.get(plan['name'], []) for f in (ROOT / plan['scope'] / d).glob('*.lean')}
    return [(m, 'documented' if m in documented or m in extra else 'supplemental') for m in sorted(meta['modules'])]

IMPORT_RE = re.compile(r'(?m)^\s*(?:public\s+|private\s+)?(?:meta\s+)?import\s+(?:all\s+)?([^\n]+)')

def import_graph(scope, name):
    """module -> direct imports, from the project's own source files (outside .lake)."""
    files = {}
    for f in scope.rglob('*.lean'):
        if '/.lake/' in str(f):
            continue
        files.setdefault(f.relative_to(scope).with_suffix('').as_posix().replace('/', '.'), f)
    graph = {}
    def src_for(mod):
        for d in EXTRA.get(name, []):
            f = scope / d / (mod.replace('.', '/') + '.lean')
            if f.exists():
                return f
        for k, f in files.items():  # srcDir may prefix the module path
            if k == mod or k.endswith('.' + mod):
                return f
        return None
    def deps(mod):
        if mod in graph:
            return graph[mod]
        graph[mod] = set()
        f = src_for(mod)
        if f:
            txt = re.sub(r'/-.*?-/', '', f.read_text(errors='replace'), flags=re.S)
            for line in IMPORT_RE.findall(txt):
                for d in line.split('--')[0].split():
                    graph[mod].add(d.replace('«', '').replace('»', ''))
        return graph[mod]
    def closure(mod, seen=None):
        seen = set() if seen is None else seen
        for d in deps(mod):
            if d not in seen:
                seen.add(d); closure(d, seen)
        return seen
    return closure

CONFLICT = re.compile(r"import (\S+) failed, environment already contains '[^']*' from (\S+)")

def run_batch(name, scope, mods, tag, env):
    tsv = OUT / (name + tag + '.tsv')
    src = LEAN_TEMPLATE.format(
        imports='\n'.join('import ' + quote_mod(m) for m, _ in mods),
        mods=', '.join(f'(`{quote_mod(m)}, "{k}")' for m, k in mods), tsv=tsv)
    lf = OUT / (name + tag + '.lean'); lf.write_text(src)
    p = subprocess.run(f'ulimit -s unlimited; lake env lean --tstack=1000000 {lf}', shell=True, cwd=scope,
                       env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, timeout=7200)
    (OUT / (name + tag + '.log')).write_text(p.stdout)
    return p, tsv

def run(plan):
    """Audit all modules; if two modules cannot be imported together (duplicate auxiliary constants such as
    lazily generated equation lemmas), move the failing import into a later batch and retry."""
    name, scope = plan['name'], ROOT / plan['scope']
    env = dict(ENV)
    if name in EXTRA:
        env['LEAN_PATH'] = ':'.join(str(scope / d) for d in EXTRA[name])
    allm = plan_modules(plan)
    mods = [(m, k) for m, k in allm if olean_exists(scope, m, name)]
    skipped = [m for m, _ in allm if not olean_exists(scope, m, name)]
    if not mods:
        return dict(name=name, status='no_modules', skipped=skipped)
    t = time.monotonic()
    closure = import_graph(scope, name)
    batches, results, moved = [mods], [], []
    i = 0
    while i < len(batches):
        tag = '' if i == 0 else f'.b{i}'
        p, tsv = run_batch(name, scope, batches[i], tag, env)
        m = CONFLICT.search(p.stdout)
        if p.returncode != 0 and m and len(moved) < 50:
            bad = m.group(1).replace('«', '').replace('»', '')
            # move every module that (transitively) imports the failing module
            hit = [x for x in batches[i] if x[0] == bad or bad in closure(x[0])]
            if hit and len(hit) < len(batches[i]):
                batches[i] = [x for x in batches[i] if x not in hit]
                if i + 1 == len(batches):
                    batches.append([])
                batches[i + 1].extend(hit); moved.append((bad, m.group(2), len(hit)))
                continue
        results.append(dict(batch=i, exit=p.returncode, modules=len(batches[i]), tail=p.stdout.strip().splitlines()[-2:]))
        i += 1
    if len(batches) > 1:  # merge batch TSVs
        parts = [OUT / (name + ('' if j == 0 else f'.b{j}') + '.tsv') for j in range(len(batches))]
        merged = ''.join(q.read_text() for q in parts if q.exists())
        (OUT / (name + '.tsv')).write_text(merged)
    return dict(name=name, exit=max(r['exit'] for r in results), secs=round(time.monotonic() - t, 1),
                modules=len(mods), batches=results, moved_for_import_conflict=moved, skipped_no_olean=skipped)

if __name__ == '__main__':
    plans = json.loads((D2 / 'plans.json').read_text())
    want = sys.argv[1:]
    for plan in plans:
        if want and plan['name'] not in want:
            continue
        if plan['name'] == 'systolic-abft-checker':
            continue  # no lake project; handled separately
        print(json.dumps(run(plan)), flush=True)
