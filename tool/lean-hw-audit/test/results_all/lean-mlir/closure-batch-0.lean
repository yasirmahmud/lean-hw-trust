import Lean
import Blase.Fast.BitStream
import Blase.Fast.Circuit
import Blase.Fast.FiniteStateMachine
import Blase.SingleWidth.Tactic
import Blase.SingleWidth.Tests
import Blase.WidthGeneralize.Tactic
import BlaseTest.QualitativeExamples
import BlaseTest.Rover
import BlasewuzlaMain
import SSA
import SSA.Projects.CIRCT.CIRCT
import SSA.Projects.CIRCT.Stream.Test
import SSA.Projects.FullyHomomorphicEncryption
import SSA.Projects.FullyHomomorphicEncryption.Basic
import SSA.Projects.FullyHomomorphicEncryption.PaperExamples
import SSA.Projects.FullyHomomorphicEncryption.PrettySyntax
import SSA.Projects.FullyHomomorphicEncryption.Statements
import SSA.Projects.FullyHomomorphicEncryption.Syntax
import SSA.Projects.Holor.Holor
import SSA.Projects.InstCombine.Alive
import SSA.Projects.InstCombine.ComWrappers
import SSA.Projects.InstCombine.ForLean
import SSA.Projects.InstCombine.ForStd
import SSA.Projects.InstCombine.HackersDelight.ch2_1DeMorgan
import SSA.Projects.InstCombine.HackersDelight.ch2_2AdditionAndLogicalOps
import SSA.Projects.InstCombine.LLVM.Lemmas
import SSA.Projects.InstCombine.LLVM.SimpSet
import SSA.Projects.InstCombine.PaperExamples
import SSA.Projects.InstCombine.Refinement
import SSA.Projects.InstCombine.Tactic
import SSA.Projects.InstCombine.Tactic.ReduceModTwoPow
import SSA.Projects.InstCombine.Tactic.SimpLLVM
import SSA.Projects.InstCombine.TacticAuto
import SSA.Projects.InstCombine.Test
import SSA.Projects.LLVMRiscV.Evaluation.«LLVM-bug-reports».issue_59876
import SSA.Projects.LLVMRiscV.PeepholeRefine
import SSA.Projects.LLVMRiscV.Pipeline.icmp
import SSA.Projects.LLVMRiscV.Pipeline.mul
import SSA.Projects.LLVMRiscV.Pipeline.tactics.SimpLowering
import SSA.Projects.LLVMRiscV.Tests.Lowering
import SSA.Projects.LeanMlirCommon.LeanMlirCommon
import SSA.Projects.LeanMlirCommon.SimplyTyped.Basic
import SSA.Projects.LeanMlirCommon.SimplyTyped.Context
import SSA.Projects.LeanMlirCommon.SimplyTyped.Substitution
import SSA.Projects.LeanMlirCommon.SimplyTyped.WellTyped
import SSA.Projects.LeanMlirCommon.UnTyped.Basic
import SSA.Projects.LeanMlirCommon.UnTyped.Substitution
import SSA.Projects.PaperExamples.PaperExamples
import SSA.Projects.SLLVM.Dialect
import SSA.Projects.SLLVM.Dialect.Basic
import SSA.Projects.SLLVM.Dialect.Refinement
import SSA.Projects.SLLVM.Dialect.Semantics
import SSA.Projects.SLLVM.Dialect.Semantics.ArithSemantics
import SSA.Projects.SLLVM.Dialect.Semantics.EffectM
import SSA.Projects.SLLVM.Dialect.Semantics.HasUB
import SSA.Projects.SLLVM.Dialect.Semantics.Memory
import SSA.Projects.SLLVM.Dialect.Semantics.MemorySemantics
import SSA.Projects.SLLVM.Dialect.Syntax
import SSA.Projects.SLLVM.Dialect.Syntax.Parser
import SSA.Projects.SLLVM.SLLVM
import SSA.Projects.SLLVM.Tactic
import SSA.Projects.SLLVM.Tactic.SimpSet
import SSA.Projects.Scf.ScfFunctor
import SSA.Projects.Tensor1D.Tensor1D
import SSA.Projects.Tensor2D.Tensor2D
import TacBench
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

def auditMods : Array (Name × String) := #[(`Blase.Fast.BitStream, "supplemental"), (`Blase.Fast.Circuit, "supplemental"), (`Blase.Fast.FiniteStateMachine, "supplemental"), (`Blase.SingleWidth.Tactic, "supplemental"), (`Blase.SingleWidth.Tests, "supplemental"), (`Blase.WidthGeneralize.Tactic, "supplemental"), (`BlaseTest.QualitativeExamples, "supplemental"), (`BlaseTest.Rover, "supplemental"), (`BlasewuzlaMain, "supplemental"), (`SSA, "documented"), (`SSA.Projects.CIRCT.CIRCT, "documented"), (`SSA.Projects.CIRCT.Stream.Test, "supplemental"), (`SSA.Projects.FullyHomomorphicEncryption, "documented"), (`SSA.Projects.FullyHomomorphicEncryption.Basic, "documented"), (`SSA.Projects.FullyHomomorphicEncryption.PaperExamples, "documented"), (`SSA.Projects.FullyHomomorphicEncryption.PrettySyntax, "documented"), (`SSA.Projects.FullyHomomorphicEncryption.Statements, "documented"), (`SSA.Projects.FullyHomomorphicEncryption.Syntax, "documented"), (`SSA.Projects.Holor.Holor, "documented"), (`SSA.Projects.InstCombine.Alive, "documented"), (`SSA.Projects.InstCombine.ComWrappers, "documented"), (`SSA.Projects.InstCombine.ForLean, "documented"), (`SSA.Projects.InstCombine.ForStd, "documented"), (`SSA.Projects.InstCombine.HackersDelight.ch2_1DeMorgan, "documented"), (`SSA.Projects.InstCombine.HackersDelight.ch2_2AdditionAndLogicalOps, "documented"), (`SSA.Projects.InstCombine.LLVM.Lemmas, "documented"), (`SSA.Projects.InstCombine.LLVM.SimpSet, "documented"), (`SSA.Projects.InstCombine.PaperExamples, "documented"), (`SSA.Projects.InstCombine.Refinement, "documented"), (`SSA.Projects.InstCombine.Tactic, "documented"), (`SSA.Projects.InstCombine.Tactic.ReduceModTwoPow, "documented"), (`SSA.Projects.InstCombine.Tactic.SimpLLVM, "documented"), (`SSA.Projects.InstCombine.TacticAuto, "documented"), (`SSA.Projects.InstCombine.Test, "documented"), (`SSA.Projects.LLVMRiscV.Evaluation.«LLVM-bug-reports».issue_59876, "supplemental"), (`SSA.Projects.LLVMRiscV.PeepholeRefine, "supplemental"), (`SSA.Projects.LLVMRiscV.Pipeline.icmp, "supplemental"), (`SSA.Projects.LLVMRiscV.Pipeline.mul, "supplemental"), (`SSA.Projects.LLVMRiscV.Pipeline.tactics.SimpLowering, "supplemental"), (`SSA.Projects.LLVMRiscV.Tests.Lowering, "supplemental"), (`SSA.Projects.LeanMlirCommon.LeanMlirCommon, "documented"), (`SSA.Projects.LeanMlirCommon.SimplyTyped.Basic, "documented"), (`SSA.Projects.LeanMlirCommon.SimplyTyped.Context, "documented"), (`SSA.Projects.LeanMlirCommon.SimplyTyped.Substitution, "documented"), (`SSA.Projects.LeanMlirCommon.SimplyTyped.WellTyped, "documented"), (`SSA.Projects.LeanMlirCommon.UnTyped.Basic, "documented"), (`SSA.Projects.LeanMlirCommon.UnTyped.Substitution, "documented"), (`SSA.Projects.PaperExamples.PaperExamples, "documented"), (`SSA.Projects.SLLVM.Dialect, "documented"), (`SSA.Projects.SLLVM.Dialect.Basic, "documented"), (`SSA.Projects.SLLVM.Dialect.Refinement, "documented"), (`SSA.Projects.SLLVM.Dialect.Semantics, "documented"), (`SSA.Projects.SLLVM.Dialect.Semantics.ArithSemantics, "documented"), (`SSA.Projects.SLLVM.Dialect.Semantics.EffectM, "documented"), (`SSA.Projects.SLLVM.Dialect.Semantics.HasUB, "documented"), (`SSA.Projects.SLLVM.Dialect.Semantics.Memory, "documented"), (`SSA.Projects.SLLVM.Dialect.Semantics.MemorySemantics, "documented"), (`SSA.Projects.SLLVM.Dialect.Syntax, "documented"), (`SSA.Projects.SLLVM.Dialect.Syntax.Parser, "documented"), (`SSA.Projects.SLLVM.SLLVM, "documented"), (`SSA.Projects.SLLVM.Tactic, "documented"), (`SSA.Projects.SLLVM.Tactic.SimpSet, "documented"), (`SSA.Projects.Scf.ScfFunctor, "documented"), (`SSA.Projects.Tensor1D.Tensor1D, "documented"), (`SSA.Projects.Tensor2D.Tensor2D, "documented"), (`TacBench, "supplemental")]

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
  IO.FS.writeFile "$ROOT/tools/lean-hw-audit/test/results_all/lean-mlir/closure-batch-0.tsv" out
  IO.println s!"AUDITED {n} theorems; crosschecked {checked} vs collectAxioms; mismatches {mismatch}"
