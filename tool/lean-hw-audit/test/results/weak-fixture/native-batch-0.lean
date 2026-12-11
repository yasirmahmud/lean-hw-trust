import Lean
import NativeFixture
import WeakFixture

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
  let wanted : Array String := #["nativeOverride._native.native_decide.ax_1_1"]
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
  IO.FS.writeFile "$ROOT/tools/lean-hw-audit/test/results/weak-fixture/native-batch-0.tsv" out
