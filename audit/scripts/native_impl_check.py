"""For theorems whose axiom closure reaches a project @[implemented_by] constant AND a native aux axiom:
compute the constant closure of each native aux axiom alone (i.e. of what is actually evaluated natively)
and report project @[implemented_by]/@[extern] constants it reaches."""
import json, subprocess, sys
from pathlib import Path
import importlib.util
spec = importlib.util.spec_from_file_location('ta', str(Path(__file__).resolve().parent / 'trust_audit.py'))
ta = importlib.util.module_from_spec(spec); spec.loader.exec_module(ta)
P = {p['name']: p for p in json.load(open(str(ta.ROOT / 'audit/stage2/plans.json')))}
TPL = """open Lean
partial def cl (env : Environment) (c : Name) (seen : NameSet) : NameSet := Id.run do
  if seen.contains c then return seen
  let mut s := seen.insert c
  match env.find? c with
  | some (.defnInfo v) => for d in v.value.getUsedConstants ++ v.type.getUsedConstants do s := cl env d s
  | some (.opaqueInfo v) => for d in v.value.getUsedConstants do s := cl env d s
  | some ci => for d in ci.type.getUsedConstants do s := cl env d s
  | none => pure ()
  if let some (.inductInfo iv) := env.find? c then for d in iv.ctors do s := cl env d s
  return s
#eval show CoreM Unit from do
  let env ← getEnv
  for ax in #[AXS] do
    let some _ := env.find? ax | IO.println s!"MISSING {ax}"
    let s := cl env ax {}
    let core := [`Init, `Std, `Lean, `Mathlib, `Batteries]
    let hits := s.toList.filter fun c =>
      ((Lean.Compiler.getImplementedBy? env c).isSome || Lean.isExtern env c) &&
      (match env.getModuleIdxFor? c with
       | some i => !core.any (·.isPrefixOf env.header.moduleNames[i.toNat]!)
       | none => false)
    IO.println s!"NATIVE {ax}: closure {s.size} consts; project impl/extern reached: {hits}"
"""
for proj in sys.argv[1:]:
    axs, mods = set(), set()
    for l in open(str(ta.OUT / (proj + '.tsv'))):
        t, m, k, a = l.rstrip('\n').split('\t')
        if 'MARK.impl' in a and '_native' in a:
            mods.add(m); axs.update(x for x in a.split(',') if '._native.' in x)
    if not axs:
        print(proj, 'nothing to check'); continue
    src = 'import Lean\n' + ''.join('import %s\n' % ta.quote_mod(m) for m in sorted(mods)) + \
          TPL.replace('AXS', ', '.join('`' + ta.quote_mod(a) for a in sorted(axs)))
    f = ta.OUT / ('_native_impl_%s.lean' % proj); f.write_text(src)
    r = subprocess.run('ulimit -s unlimited; lake env lean --tstack=1000000 %s' % f, shell=True,
                       cwd=str(ta.ROOT / P[proj]['scope']), env=ta.ENV, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, universal_newlines=True)
    (ta.OUT / ('_native_impl_%s.log' % proj)).write_text(r.stdout)
    print(proj, len(axs), 'native aux axioms, exit', r.returncode)
    print('\n'.join(l[:240] for l in r.stdout.splitlines() if 'NATIVE' in l or 'error' in l))
