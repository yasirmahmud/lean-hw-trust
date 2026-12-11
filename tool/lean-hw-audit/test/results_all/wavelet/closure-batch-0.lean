import Lean
import Wavelet.Compile.Fn
import Wavelet.Compile.MapChans
import Wavelet.Compile.Prog
import Wavelet.Data.Basic
import Wavelet.Dataflow.AffineChan
import Wavelet.Dataflow.AsyncOp
import Wavelet.Dataflow.ChanMap
import Wavelet.Dataflow.Proc
import Wavelet.Determinacy.OpSpec
import Wavelet.Determinacy.PCM
import Wavelet.Semantics.Defs
import Wavelet.Semantics.Link
import Wavelet.Semantics.Lts
import Wavelet.Semantics.OpInterp
import Wavelet.Seq.AffineVar
import Wavelet.Seq.Fn
import Wavelet.Seq.Prog
import Wavelet.Seq.VarMap
import Wavelet.Thm
import Wavelet.Thm.Compile
import Wavelet.Thm.Compile.AffineOp
import Wavelet.Thm.Compile.Fn
import Wavelet.Thm.Compile.Fn.AffineVar
import Wavelet.Thm.Compile.Fn.Lemmas
import Wavelet.Thm.Compile.Fn.Simulation
import Wavelet.Thm.Compile.Fn.Simulation.Br
import Wavelet.Thm.Compile.Fn.Simulation.BrMerges
import Wavelet.Thm.Compile.Fn.Simulation.Init
import Wavelet.Thm.Compile.Fn.Simulation.Invariants
import Wavelet.Thm.Compile.Fn.Simulation.Op
import Wavelet.Thm.Compile.Fn.Simulation.Ret
import Wavelet.Thm.Compile.Fn.Simulation.Tail
import Wavelet.Thm.Compile.MapChans
import Wavelet.Thm.Compile.Prog
import Wavelet.Thm.Compile.Prog.AffineVar
import Wavelet.Thm.Compile.Prog.Simulation
import Wavelet.Thm.Data
import Wavelet.Thm.Data.Function
import Wavelet.Thm.Data.List
import Wavelet.Thm.Data.Vector
import Wavelet.Thm.Dataflow
import Wavelet.Thm.Dataflow.AffineChan
import Wavelet.Thm.Dataflow.AltStep
import Wavelet.Thm.Dataflow.ChanMap
import Wavelet.Thm.Dataflow.EqMod
import Wavelet.Thm.Dataflow.IndexedStep
import Wavelet.Thm.Determinacy
import Wavelet.Thm.Determinacy.Confluence
import Wavelet.Thm.Determinacy.Congr
import Wavelet.Thm.Determinacy.Convert
import Wavelet.Thm.Determinacy.Defs
import Wavelet.Thm.Determinacy.Determinism
import Wavelet.Thm.Determinacy.DisjointTokens
import Wavelet.Thm.Determinacy.HasNoTokenConst
import Wavelet.Thm.Determinacy.Hetero
import Wavelet.Thm.Determinacy.MapTokens
import Wavelet.Thm.Determinacy.OpSpec
import Wavelet.Thm.Determinacy.PCM
import Wavelet.Thm.HighLevel
import Wavelet.Thm.Semantics
import Wavelet.Thm.Semantics.Confluence
import Wavelet.Thm.Semantics.Guard
import Wavelet.Thm.Semantics.Invariant
import Wavelet.Thm.Semantics.Label
import Wavelet.Thm.Semantics.Link
import Wavelet.Thm.Semantics.OpInterp
import Wavelet.Thm.Semantics.Simulation
import Wavelet.Thm.Seq
import Wavelet.Thm.Seq.AffineVar
import Wavelet.Thm.Seq.Invariants
import Wavelet.Thm.Seq.Prog
import Wavelet.Thm.Seq.VarMap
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

def auditMods : Array (Name × String) := #[(`Wavelet.Compile.Fn, "supplemental"), (`Wavelet.Compile.MapChans, "supplemental"), (`Wavelet.Compile.Prog, "supplemental"), (`Wavelet.Data.Basic, "supplemental"), (`Wavelet.Dataflow.AffineChan, "supplemental"), (`Wavelet.Dataflow.AsyncOp, "supplemental"), (`Wavelet.Dataflow.ChanMap, "supplemental"), (`Wavelet.Dataflow.Proc, "supplemental"), (`Wavelet.Determinacy.OpSpec, "supplemental"), (`Wavelet.Determinacy.PCM, "supplemental"), (`Wavelet.Semantics.Defs, "supplemental"), (`Wavelet.Semantics.Link, "supplemental"), (`Wavelet.Semantics.Lts, "supplemental"), (`Wavelet.Semantics.OpInterp, "supplemental"), (`Wavelet.Seq.AffineVar, "supplemental"), (`Wavelet.Seq.Fn, "supplemental"), (`Wavelet.Seq.Prog, "supplemental"), (`Wavelet.Seq.VarMap, "supplemental"), (`Wavelet.Thm, "documented"), (`Wavelet.Thm.Compile, "documented"), (`Wavelet.Thm.Compile.AffineOp, "documented"), (`Wavelet.Thm.Compile.Fn, "documented"), (`Wavelet.Thm.Compile.Fn.AffineVar, "documented"), (`Wavelet.Thm.Compile.Fn.Lemmas, "documented"), (`Wavelet.Thm.Compile.Fn.Simulation, "documented"), (`Wavelet.Thm.Compile.Fn.Simulation.Br, "documented"), (`Wavelet.Thm.Compile.Fn.Simulation.BrMerges, "documented"), (`Wavelet.Thm.Compile.Fn.Simulation.Init, "documented"), (`Wavelet.Thm.Compile.Fn.Simulation.Invariants, "documented"), (`Wavelet.Thm.Compile.Fn.Simulation.Op, "documented"), (`Wavelet.Thm.Compile.Fn.Simulation.Ret, "documented"), (`Wavelet.Thm.Compile.Fn.Simulation.Tail, "documented"), (`Wavelet.Thm.Compile.MapChans, "documented"), (`Wavelet.Thm.Compile.Prog, "documented"), (`Wavelet.Thm.Compile.Prog.AffineVar, "documented"), (`Wavelet.Thm.Compile.Prog.Simulation, "documented"), (`Wavelet.Thm.Data, "documented"), (`Wavelet.Thm.Data.Function, "documented"), (`Wavelet.Thm.Data.List, "documented"), (`Wavelet.Thm.Data.Vector, "documented"), (`Wavelet.Thm.Dataflow, "documented"), (`Wavelet.Thm.Dataflow.AffineChan, "documented"), (`Wavelet.Thm.Dataflow.AltStep, "documented"), (`Wavelet.Thm.Dataflow.ChanMap, "documented"), (`Wavelet.Thm.Dataflow.EqMod, "documented"), (`Wavelet.Thm.Dataflow.IndexedStep, "documented"), (`Wavelet.Thm.Determinacy, "documented"), (`Wavelet.Thm.Determinacy.Confluence, "documented"), (`Wavelet.Thm.Determinacy.Congr, "documented"), (`Wavelet.Thm.Determinacy.Convert, "documented"), (`Wavelet.Thm.Determinacy.Defs, "documented"), (`Wavelet.Thm.Determinacy.Determinism, "documented"), (`Wavelet.Thm.Determinacy.DisjointTokens, "documented"), (`Wavelet.Thm.Determinacy.HasNoTokenConst, "documented"), (`Wavelet.Thm.Determinacy.Hetero, "documented"), (`Wavelet.Thm.Determinacy.MapTokens, "documented"), (`Wavelet.Thm.Determinacy.OpSpec, "documented"), (`Wavelet.Thm.Determinacy.PCM, "documented"), (`Wavelet.Thm.HighLevel, "documented"), (`Wavelet.Thm.Semantics, "documented"), (`Wavelet.Thm.Semantics.Confluence, "documented"), (`Wavelet.Thm.Semantics.Guard, "documented"), (`Wavelet.Thm.Semantics.Invariant, "documented"), (`Wavelet.Thm.Semantics.Label, "documented"), (`Wavelet.Thm.Semantics.Link, "documented"), (`Wavelet.Thm.Semantics.OpInterp, "documented"), (`Wavelet.Thm.Semantics.Simulation, "documented"), (`Wavelet.Thm.Seq, "documented"), (`Wavelet.Thm.Seq.AffineVar, "documented"), (`Wavelet.Thm.Seq.Invariants, "documented"), (`Wavelet.Thm.Seq.Prog, "documented"), (`Wavelet.Thm.Seq.VarMap, "documented")]

#eval show CoreM Unit from do
  let env ← getEnv
  let mut st : Std.HashMap Name (Array Name) := {}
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
          IO.println s!"MISMATCH {c} mine={mine} ref={ref}"
      out := out ++ s!"{c}\t{m}\t{kind}\t" ++ ",".intercalate (axs.toList.map toString) ++ "\n"
  IO.FS.writeFile "$ROOT/tools/lean-hw-audit/test/results_all/wavelet/closure-batch-0.tsv" out
  IO.println s!"AUDITED {n} theorems; crosschecked {checked} vs collectAxioms; mismatches {mismatch}"
