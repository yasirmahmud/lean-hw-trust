import Lean
import Designs
import Designs.AsyncFifo.Challenge
import Designs.AsyncFifo.Interface
import Designs.AsyncFifo.Model
import Designs.AsyncFifo.Progress
import Designs.AsyncFifo.Proof
import Designs.AsyncFifo.QueueRefinement
import Designs.AsyncFifo.Spec
import Designs.AsyncFifo.Word
import Designs.CircularFifo.Challenge
import Designs.Counter.Challenge
import Designs.Counter.Interface
import Designs.Counter.Spec
import Designs.Counter.Word
import Designs.Euler
import Designs.Euler.Bcd
import Designs.Euler.Kit
import Designs.Euler.P010
import Designs.Euler.P014
import Designs.Euler.P025
import Designs.Euler.P031
import Designs.Euler.P043
import Designs.Euler.P048
import Designs.Euler.P057
import Designs.Euler.P058
import Designs.Euler.P092
import Designs.Euler.P097
import Designs.Euler.Report
import Designs.Fifo.Challenge
import Designs.Fifo.Circular
import Designs.Fifo.CircularProof
import Designs.Fifo.CircularQueue
import Designs.Fifo.CircularWord
import Designs.Fifo.Interface
import Designs.Fifo.Spec
import Designs.Fifo.Word
import Designs.Optimized.Transfer
import Designs.RAM.Challenge
import Designs.RAM.Interface
import Designs.RAM.Word
import Designs.Review
import Designs.RtlOps
import Designs.SkidBuffer.Challenge
import Designs.SkidBuffer.Interface
import Designs.SkidBuffer.Spec
import Designs.SkidBuffer.Word
import Designs.Toy16.Challenge
import Designs.Toy16.Interface
import Designs.Toy16.Programs
import Designs.Toy16.Spec
import Designs.Toy16.Word
import Designs.Toy16.WordAlu
import Designs.Toy16.WordBody
import Designs.Toy16.WordCore
import Designs.Toy16.WordProof
import Designs.Toy16.WordRefinement
import Designs.Toy16.WordStep
import HDLean
import HDLean.Backend.AigerBinary
import HDLean.Backend.AigerProved
import HDLean.Backend.DagEmit
import HDLean.Backend.DagEmitValidated
import HDLean.Backend.Graph
import HDLean.Backend.RTLILProved
import HDLean.Backend.SystemVerilogProved
import HDLean.Backend.TextCodec
import HDLean.Backend.TextGrammar
import HDLean.Backend.Validate
import HDLean.Core.Dag
import HDLean.Lib.Memory
import HDLean.Lib.Network
import HDLean.Netlist.DagLower
import HDLean.Netlist.DagTight
import HDLean.Netlist.Optimize
import HDLean.Rtl.Blast.Cell
import HDLean.Rtl.Blast.Correct
import HDLean.Rtl.Blast.Module
import HDLean.Rtl.Blast.Reset
import HDLean.Rtl.Blast.ToDag
import HDLean.Rtl.Blast.Top
import HDLean.Rtl.Blast.Vec
import HDLean.Rtl.Build
import HDLean.Rtl.Bundle
import HDLean.Rtl.Compact
import HDLean.Rtl.Design
import HDLean.Rtl.Hoare
import HDLean.Rtl.Instance
import HDLean.Rtl.Lex
import HDLean.Rtl.Mealy
import HDLean.Rtl.MealyCells
import HDLean.Rtl.MealyDesign
import HDLean.Rtl.Memory
import HDLean.Rtl.Multi
import HDLean.Rtl.MultiText
import HDLean.Rtl.Named
import HDLean.Rtl.Optimize
import HDLean.Rtl.RTLIL
import HDLean.Rtl.RTLILProof
import HDLean.Rtl.RTLILStmt
import HDLean.Rtl.Record
import HDLean.Rtl.Semantics
import HDLean.Rtl.Syntax
import HDLean.Rtl.SystemVerilog
import HDLean.Rtl.Tactic
import HDLean.Rtl.TextBase
import HDLean.Rtl.Valid
import HDLean.Semantics.Clock
import HDLean.Semantics.Composition
import HDLean.Semantics.GrayProof
import HDLean.Semantics.Machine
import HDLean.Semantics.Reset
import HDLean.Semantics.Retirement
import HDLean.Verification.Simulation
import Tests
import Tests.BackendProved
import Tests.Dag
import Tests.Euler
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

def auditMods : Array (Name × String) := #[(`Designs, "documented"), (`Designs.AsyncFifo.Challenge, "documented"), (`Designs.AsyncFifo.Interface, "documented"), (`Designs.AsyncFifo.Model, "documented"), (`Designs.AsyncFifo.Progress, "documented"), (`Designs.AsyncFifo.Proof, "documented"), (`Designs.AsyncFifo.QueueRefinement, "documented"), (`Designs.AsyncFifo.Spec, "documented"), (`Designs.AsyncFifo.Word, "documented"), (`Designs.CircularFifo.Challenge, "documented"), (`Designs.Counter.Challenge, "documented"), (`Designs.Counter.Interface, "documented"), (`Designs.Counter.Spec, "documented"), (`Designs.Counter.Word, "documented"), (`Designs.Euler, "supplemental"), (`Designs.Euler.Bcd, "supplemental"), (`Designs.Euler.Kit, "supplemental"), (`Designs.Euler.P010, "supplemental"), (`Designs.Euler.P014, "supplemental"), (`Designs.Euler.P025, "supplemental"), (`Designs.Euler.P031, "supplemental"), (`Designs.Euler.P043, "supplemental"), (`Designs.Euler.P048, "supplemental"), (`Designs.Euler.P057, "supplemental"), (`Designs.Euler.P058, "supplemental"), (`Designs.Euler.P092, "supplemental"), (`Designs.Euler.P097, "supplemental"), (`Designs.Euler.Report, "supplemental"), (`Designs.Fifo.Challenge, "documented"), (`Designs.Fifo.Circular, "documented"), (`Designs.Fifo.CircularProof, "documented"), (`Designs.Fifo.CircularQueue, "documented"), (`Designs.Fifo.CircularWord, "documented"), (`Designs.Fifo.Interface, "documented"), (`Designs.Fifo.Spec, "documented"), (`Designs.Fifo.Word, "documented"), (`Designs.Optimized.Transfer, "documented"), (`Designs.RAM.Challenge, "documented"), (`Designs.RAM.Interface, "documented"), (`Designs.RAM.Word, "documented"), (`Designs.Review, "documented"), (`Designs.RtlOps, "documented"), (`Designs.SkidBuffer.Challenge, "documented"), (`Designs.SkidBuffer.Interface, "documented"), (`Designs.SkidBuffer.Spec, "documented"), (`Designs.SkidBuffer.Word, "documented"), (`Designs.Toy16.Challenge, "documented"), (`Designs.Toy16.Interface, "documented"), (`Designs.Toy16.Programs, "documented"), (`Designs.Toy16.Spec, "documented"), (`Designs.Toy16.Word, "documented"), (`Designs.Toy16.WordAlu, "documented"), (`Designs.Toy16.WordBody, "documented"), (`Designs.Toy16.WordCore, "documented"), (`Designs.Toy16.WordProof, "documented"), (`Designs.Toy16.WordRefinement, "documented"), (`Designs.Toy16.WordStep, "documented"), (`HDLean, "documented"), (`HDLean.Backend.AigerBinary, "documented"), (`HDLean.Backend.AigerProved, "documented"), (`HDLean.Backend.DagEmit, "documented"), (`HDLean.Backend.DagEmitValidated, "documented"), (`HDLean.Backend.Graph, "documented"), (`HDLean.Backend.RTLILProved, "documented"), (`HDLean.Backend.SystemVerilogProved, "documented"), (`HDLean.Backend.TextCodec, "documented"), (`HDLean.Backend.TextGrammar, "documented"), (`HDLean.Backend.Validate, "documented"), (`HDLean.Core.Dag, "documented"), (`HDLean.Lib.Memory, "documented"), (`HDLean.Lib.Network, "documented"), (`HDLean.Netlist.DagLower, "documented"), (`HDLean.Netlist.DagTight, "documented"), (`HDLean.Netlist.Optimize, "documented"), (`HDLean.Rtl.Blast.Cell, "documented"), (`HDLean.Rtl.Blast.Correct, "documented"), (`HDLean.Rtl.Blast.Module, "documented"), (`HDLean.Rtl.Blast.Reset, "documented"), (`HDLean.Rtl.Blast.ToDag, "documented"), (`HDLean.Rtl.Blast.Top, "documented"), (`HDLean.Rtl.Blast.Vec, "documented"), (`HDLean.Rtl.Build, "documented"), (`HDLean.Rtl.Bundle, "documented"), (`HDLean.Rtl.Compact, "documented"), (`HDLean.Rtl.Design, "documented"), (`HDLean.Rtl.Hoare, "documented"), (`HDLean.Rtl.Instance, "documented"), (`HDLean.Rtl.Lex, "documented"), (`HDLean.Rtl.Mealy, "documented"), (`HDLean.Rtl.MealyCells, "documented"), (`HDLean.Rtl.MealyDesign, "documented"), (`HDLean.Rtl.Memory, "documented"), (`HDLean.Rtl.Multi, "documented"), (`HDLean.Rtl.MultiText, "documented"), (`HDLean.Rtl.Named, "documented"), (`HDLean.Rtl.Optimize, "documented"), (`HDLean.Rtl.RTLIL, "documented"), (`HDLean.Rtl.RTLILProof, "documented"), (`HDLean.Rtl.RTLILStmt, "documented"), (`HDLean.Rtl.Record, "documented"), (`HDLean.Rtl.Semantics, "documented"), (`HDLean.Rtl.Syntax, "documented"), (`HDLean.Rtl.SystemVerilog, "documented"), (`HDLean.Rtl.Tactic, "documented"), (`HDLean.Rtl.TextBase, "documented"), (`HDLean.Rtl.Valid, "documented"), (`HDLean.Semantics.Clock, "documented"), (`HDLean.Semantics.Composition, "documented"), (`HDLean.Semantics.GrayProof, "documented"), (`HDLean.Semantics.Machine, "documented"), (`HDLean.Semantics.Reset, "documented"), (`HDLean.Semantics.Retirement, "documented"), (`HDLean.Verification.Simulation, "documented"), (`Tests, "documented"), (`Tests.BackendProved, "documented"), (`Tests.Dag, "documented"), (`Tests.Euler, "documented")]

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
  IO.FS.writeFile "$ROOT/tools/lean-hw-audit/test/results_all/HDLean/closure-batch-0.tsv" out
  IO.println s!"AUDITED {n} theorems; crosschecked {checked} vs collectAxioms; mismatches {mismatch}"
