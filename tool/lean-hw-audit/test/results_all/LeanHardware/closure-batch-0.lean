import Lean
import ALUCircuit
import AcceptCircuit
import Circuit
import ControlCircuit
import DecodeFields
import DecodeSpec
import DecoderCircuit
import DecoderTable
import Diagnosis
import DispatchCircuit
import Events
import Forwarding
import ISA
import ImportCertificate
import ImportedData
import LeanRTL
import LeanRTL.Core.Backend
import LeanRTL.Core.BackendSem
import LeanRTL.Core.Check
import LeanRTL.Core.CheckWidth
import LeanRTL.Core.CheckWidthFast
import LeanRTL.Core.Compiler
import LeanRTL.Core.CompilerCorrect
import LeanRTL.Core.CompilerCorrectSeq
import LeanRTL.Core.CompilerDeterministic
import LeanRTL.Core.CompilerModuleCorrect
import LeanRTL.Core.Coverage
import LeanRTL.Core.DSL
import LeanRTL.Core.FourState
import LeanRTL.Core.FourStateArithmeticCorrect
import LeanRTL.Core.FourStateClocked
import LeanRTL.Core.FourStateComparisonCorrect
import LeanRTL.Core.FourStateCompilerCorrect
import LeanRTL.Core.FourStateControl
import LeanRTL.Core.FourStateDAG
import LeanRTL.Core.FourStateEncoding
import LeanRTL.Core.FourStateEncodingCorrect
import LeanRTL.Core.FourStateEnvironmentCorrect
import LeanRTL.Core.FourStateModuleCorrect
import LeanRTL.Core.FourStateNBA
import LeanRTL.Core.FourStateNetlist
import LeanRTL.Core.FourStatePmuxCorrect
import LeanRTL.Core.FourStateProcedural
import LeanRTL.Core.FourStateResolved
import LeanRTL.Core.FourStateShiftCorrect
import LeanRTL.Core.FourStateStructuralCorrect
import LeanRTL.Core.FourStateSubstitution
import LeanRTL.Core.FourStateSystem
import LeanRTL.Core.FourStateTimed
import LeanRTL.Core.FourStateTransition
import LeanRTL.Core.FourStateVerilog
import LeanRTL.Core.HierCorrect
import LeanRTL.Core.HierRefine
import LeanRTL.Core.HierSeqBridge
import LeanRTL.Core.HierSeqCorrect
import LeanRTL.Core.MemSemantics
import LeanRTL.Core.NativeMemory
import LeanRTL.Core.NetTrace
import LeanRTL.Core.Optimize
import LeanRTL.Core.PModule
import LeanRTL.Core.ParamBackend
import LeanRTL.Core.ParamTemplates
import LeanRTL.Core.ProcVerilog
import LeanRTL.Core.Refine
import LeanRTL.Core.Semantics
import LeanRTL.Core.Spec
import LeanRTL.Core.Spec.Model
import LeanRTL.Core.Symbolic
import LeanRTL.Core.Syntax
import LeanSpec
import LeanSpec.Core
import LeanSpec.Handoff
import LeanSpec.Property
import MemALUCircuit
import MemControlCircuit
import MemDecode
import MemDecoderCircuit
import MemEvents
import MemExecuteCircuit
import MemFrontCircuit
import MemISA
import MemMemoryCircuit
import MemMemoryCommit
import MemMetadata
import MemNativeLanes
import MemNativeMemory
import MemNativeStore
import MemNetlistStep
import MemPhysical
import MemPipeline
import MemRaw
import MemRawBridge
import MemRawProof
import MemRefinement
import MemRelation
import MemStageRefinement
import MemStorageCircuit
import MemWordRefinement
import MemoryCircuit
import MemoryDiagnosis
import MemoryShallow
import Mutants
import NativeCertificate
import NativeImported
import NetFacts
import NetlistStep
import PacketPC
import Physical
import Pipeline
import RawCPU
import Refinement
import Shallow
import SourceRefinement
import SpecIR.Machine
import SpecIR.Val
import StorageCircuit
import Trace
import WordMath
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

def auditMods : Array (Name × String) := #[(`ALUCircuit, "documented"), (`AcceptCircuit, "documented"), (`Circuit, "documented"), (`ControlCircuit, "documented"), (`DecodeFields, "documented"), (`DecodeSpec, "documented"), (`DecoderCircuit, "documented"), (`DecoderTable, "documented"), (`Diagnosis, "documented"), (`DispatchCircuit, "documented"), (`Events, "documented"), (`Forwarding, "documented"), (`ISA, "documented"), (`ImportCertificate, "documented"), (`ImportedData, "documented"), (`LeanRTL, "documented"), (`LeanRTL.Core.Backend, "documented"), (`LeanRTL.Core.BackendSem, "documented"), (`LeanRTL.Core.Check, "documented"), (`LeanRTL.Core.CheckWidth, "documented"), (`LeanRTL.Core.CheckWidthFast, "documented"), (`LeanRTL.Core.Compiler, "documented"), (`LeanRTL.Core.CompilerCorrect, "documented"), (`LeanRTL.Core.CompilerCorrectSeq, "documented"), (`LeanRTL.Core.CompilerDeterministic, "documented"), (`LeanRTL.Core.CompilerModuleCorrect, "documented"), (`LeanRTL.Core.Coverage, "documented"), (`LeanRTL.Core.DSL, "documented"), (`LeanRTL.Core.FourState, "documented"), (`LeanRTL.Core.FourStateArithmeticCorrect, "documented"), (`LeanRTL.Core.FourStateClocked, "documented"), (`LeanRTL.Core.FourStateComparisonCorrect, "documented"), (`LeanRTL.Core.FourStateCompilerCorrect, "documented"), (`LeanRTL.Core.FourStateControl, "documented"), (`LeanRTL.Core.FourStateDAG, "documented"), (`LeanRTL.Core.FourStateEncoding, "documented"), (`LeanRTL.Core.FourStateEncodingCorrect, "documented"), (`LeanRTL.Core.FourStateEnvironmentCorrect, "documented"), (`LeanRTL.Core.FourStateModuleCorrect, "documented"), (`LeanRTL.Core.FourStateNBA, "documented"), (`LeanRTL.Core.FourStateNetlist, "documented"), (`LeanRTL.Core.FourStatePmuxCorrect, "documented"), (`LeanRTL.Core.FourStateProcedural, "documented"), (`LeanRTL.Core.FourStateResolved, "documented"), (`LeanRTL.Core.FourStateShiftCorrect, "documented"), (`LeanRTL.Core.FourStateStructuralCorrect, "documented"), (`LeanRTL.Core.FourStateSubstitution, "documented"), (`LeanRTL.Core.FourStateSystem, "documented"), (`LeanRTL.Core.FourStateTimed, "documented"), (`LeanRTL.Core.FourStateTransition, "documented"), (`LeanRTL.Core.FourStateVerilog, "documented"), (`LeanRTL.Core.HierCorrect, "documented"), (`LeanRTL.Core.HierRefine, "documented"), (`LeanRTL.Core.HierSeqBridge, "documented"), (`LeanRTL.Core.HierSeqCorrect, "documented"), (`LeanRTL.Core.MemSemantics, "documented"), (`LeanRTL.Core.NativeMemory, "documented"), (`LeanRTL.Core.NetTrace, "documented"), (`LeanRTL.Core.Optimize, "documented"), (`LeanRTL.Core.PModule, "documented"), (`LeanRTL.Core.ParamBackend, "documented"), (`LeanRTL.Core.ParamTemplates, "documented"), (`LeanRTL.Core.ProcVerilog, "documented"), (`LeanRTL.Core.Refine, "documented"), (`LeanRTL.Core.Semantics, "documented"), (`LeanRTL.Core.Spec, "documented"), (`LeanRTL.Core.Spec.Model, "documented"), (`LeanRTL.Core.Symbolic, "documented"), (`LeanRTL.Core.Syntax, "documented"), (`LeanSpec, "documented"), (`LeanSpec.Core, "documented"), (`LeanSpec.Handoff, "documented"), (`LeanSpec.Property, "documented"), (`MemALUCircuit, "documented"), (`MemControlCircuit, "documented"), (`MemDecode, "documented"), (`MemDecoderCircuit, "documented"), (`MemEvents, "documented"), (`MemExecuteCircuit, "documented"), (`MemFrontCircuit, "documented"), (`MemISA, "documented"), (`MemMemoryCircuit, "documented"), (`MemMemoryCommit, "documented"), (`MemMetadata, "documented"), (`MemNativeLanes, "documented"), (`MemNativeMemory, "documented"), (`MemNativeStore, "documented"), (`MemNetlistStep, "documented"), (`MemPhysical, "documented"), (`MemPipeline, "documented"), (`MemRaw, "documented"), (`MemRawBridge, "documented"), (`MemRawProof, "documented"), (`MemRefinement, "documented"), (`MemRelation, "documented"), (`MemStageRefinement, "documented"), (`MemStorageCircuit, "documented"), (`MemWordRefinement, "documented"), (`MemoryCircuit, "documented"), (`MemoryDiagnosis, "documented"), (`MemoryShallow, "documented"), (`Mutants, "documented"), (`NativeCertificate, "documented"), (`NativeImported, "documented"), (`NetFacts, "documented"), (`NetlistStep, "documented"), (`PacketPC, "documented"), (`Physical, "documented"), (`Pipeline, "documented"), (`RawCPU, "documented"), (`Refinement, "documented"), (`Shallow, "documented"), (`SourceRefinement, "documented"), (`SpecIR.Machine, "supplemental"), (`SpecIR.Val, "supplemental"), (`StorageCircuit, "documented"), (`Trace, "documented"), (`WordMath, "documented")]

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
  IO.FS.writeFile "$ROOT/tools/lean-hw-audit/test/results_all/LeanHardware/closure-batch-0.tsv" out
  IO.println s!"AUDITED {n} theorems; crosschecked {checked} vs collectAxioms; mismatches {mismatch}"
