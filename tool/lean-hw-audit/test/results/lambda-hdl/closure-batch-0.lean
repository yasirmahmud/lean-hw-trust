import Lean
import LambdaHDL
import LambdaHDL.Backend.CppSim
import LambdaHDL.Backend.FIRRTL
import LambdaHDL.Backend.SMT2
import LambdaHDL.Backend.Verilog
import LambdaHDL.Backend.XDC
import LambdaHDL.Core.AutoPipeline
import LambdaHDL.Core.AutoSchedule
import LambdaHDL.Core.Builder
import LambdaHDL.Core.Bundle
import LambdaHDL.Core.Check
import LambdaHDL.Core.CheckSupport
import LambdaHDL.Core.DAG
import LambdaHDL.Core.DCE
import LambdaHDL.Core.Domain
import LambdaHDL.Core.EHR
import LambdaHDL.Core.Estimate
import LambdaHDL.Core.Expr
import LambdaHDL.Core.FSM
import LambdaHDL.Core.Keywords
import LambdaHDL.Core.Module
import LambdaHDL.Core.Pipeline
import LambdaHDL.Core.Refinement
import LambdaHDL.Core.Schedule
import LambdaHDL.Core.Settle
import LambdaHDL.Core.Struct
import LambdaHDL.Core.Type
import LambdaHDL.Examples.AXIFunctional
import LambdaHDL.Examples.AsyncFIFORefinement
import LambdaHDL.Examples.Regressions
import LambdaHDL.Examples.Showcase
import LambdaHDL.Examples.StreamingExamples
import LambdaHDL.Examples.SupportExample
import LambdaHDL.Examples.TinyTapeout
import LambdaHDL.Examples.ULX3STop
import LambdaHDL.Examples.WideMulPipe
import LambdaHDL.Examples.XilinxUltraScale
import LambdaHDL.Explore
import LambdaHDL.Explore.Routing
import LambdaHDL.Proofs.CSEModule
import LambdaHDL.Proofs.DesignOpt
import LambdaHDL.Proofs.ScheduleORAAT
import LambdaHDL.Proofs.Soundness
import LambdaHDL.Proofs.StepCongr
import LambdaHDL.Proofs.Support
import LambdaHDL.Protocols.AXI4
import LambdaHDL.Protocols.AXI4Burst
import LambdaHDL.Protocols.AXI4Crossbar
import LambdaHDL.Protocols.AXI4Lite
import LambdaHDL.Protocols.AXI4Mux4
import LambdaHDL.Protocols.AXIS
import LambdaHDL.Protocols.AsyncFIFO
import LambdaHDL.Protocols.Cache
import LambdaHDL.Protocols.Peripherals
import LambdaHDL.Protocols.Streaming
import LambdaHDL.Protocols.Xilinx
import LambdaHDL.Sim.SMTVCD
import LambdaHDL.Sim.VCD
import LambdaHDL.StdLib
import LambdaHDL.Tactics.BitBlast
import LambdaHDL.Tests.BitBlast
import LambdaHDL.Tests.Keywords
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

def auditMods : Array (Name × String) := #[(`LambdaHDL, "documented"), (`LambdaHDL.Backend.CppSim, "documented"), (`LambdaHDL.Backend.FIRRTL, "documented"), (`LambdaHDL.Backend.SMT2, "documented"), (`LambdaHDL.Backend.Verilog, "documented"), (`LambdaHDL.Backend.XDC, "documented"), (`LambdaHDL.Core.AutoPipeline, "documented"), (`LambdaHDL.Core.AutoSchedule, "documented"), (`LambdaHDL.Core.Builder, "documented"), (`LambdaHDL.Core.Bundle, "documented"), (`LambdaHDL.Core.Check, "documented"), (`LambdaHDL.Core.CheckSupport, "documented"), (`LambdaHDL.Core.DAG, "documented"), (`LambdaHDL.Core.DCE, "documented"), (`LambdaHDL.Core.Domain, "documented"), (`LambdaHDL.Core.EHR, "documented"), (`LambdaHDL.Core.Estimate, "documented"), (`LambdaHDL.Core.Expr, "documented"), (`LambdaHDL.Core.FSM, "documented"), (`LambdaHDL.Core.Keywords, "documented"), (`LambdaHDL.Core.Module, "documented"), (`LambdaHDL.Core.Pipeline, "documented"), (`LambdaHDL.Core.Refinement, "documented"), (`LambdaHDL.Core.Schedule, "documented"), (`LambdaHDL.Core.Settle, "documented"), (`LambdaHDL.Core.Struct, "documented"), (`LambdaHDL.Core.Type, "documented"), (`LambdaHDL.Examples.AXIFunctional, "documented"), (`LambdaHDL.Examples.AsyncFIFORefinement, "documented"), (`LambdaHDL.Examples.Regressions, "documented"), (`LambdaHDL.Examples.Showcase, "documented"), (`LambdaHDL.Examples.StreamingExamples, "documented"), (`LambdaHDL.Examples.SupportExample, "documented"), (`LambdaHDL.Examples.TinyTapeout, "documented"), (`LambdaHDL.Examples.ULX3STop, "documented"), (`LambdaHDL.Examples.WideMulPipe, "documented"), (`LambdaHDL.Examples.XilinxUltraScale, "documented"), (`LambdaHDL.Explore, "documented"), (`LambdaHDL.Explore.Routing, "documented"), (`LambdaHDL.Proofs.CSEModule, "documented"), (`LambdaHDL.Proofs.DesignOpt, "documented"), (`LambdaHDL.Proofs.ScheduleORAAT, "documented"), (`LambdaHDL.Proofs.Soundness, "documented"), (`LambdaHDL.Proofs.StepCongr, "documented"), (`LambdaHDL.Proofs.Support, "documented"), (`LambdaHDL.Protocols.AXI4, "documented"), (`LambdaHDL.Protocols.AXI4Burst, "documented"), (`LambdaHDL.Protocols.AXI4Crossbar, "documented"), (`LambdaHDL.Protocols.AXI4Lite, "documented"), (`LambdaHDL.Protocols.AXI4Mux4, "documented"), (`LambdaHDL.Protocols.AXIS, "documented"), (`LambdaHDL.Protocols.AsyncFIFO, "documented"), (`LambdaHDL.Protocols.Cache, "documented"), (`LambdaHDL.Protocols.Peripherals, "documented"), (`LambdaHDL.Protocols.Streaming, "documented"), (`LambdaHDL.Protocols.Xilinx, "documented"), (`LambdaHDL.Sim.SMTVCD, "documented"), (`LambdaHDL.Sim.VCD, "documented"), (`LambdaHDL.StdLib, "documented"), (`LambdaHDL.Tactics.BitBlast, "documented"), (`LambdaHDL.Tests.BitBlast, "documented"), (`LambdaHDL.Tests.Keywords, "documented")]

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
  IO.FS.writeFile "$ROOT/tools/lean-hw-audit/test/results/lambda-hdl/closure-batch-0.tsv" out
  IO.println s!"AUDITED {n} theorems; crosschecked {checked} vs collectAxioms; mismatches {mismatch}"
