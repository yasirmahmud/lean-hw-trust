import Lean
import IP.BitNet
import IP.BitNet.Attention.DotProduct
import IP.BitNet.Attention.MultiHead
import IP.BitNet.Attention.QKVProjection
import IP.BitNet.Attention.Quantize
import IP.BitNet.Attention.ScoreVMul
import IP.BitNet.Attention.Softmax
import IP.BitNet.Attention.Top
import IP.BitNet.BitLinear.BitWidth
import IP.BitNet.BitLinear.Core
import IP.BitNet.BitLinear.Dynamic
import IP.BitNet.BitLinear.Scale
import IP.BitNet.BitLinear.Top
import IP.BitNet.Config
import IP.BitNet.Layers.ElemMul
import IP.BitNet.Layers.FFN
import IP.BitNet.Layers.RMSNorm
import IP.BitNet.Layers.ReLUSq
import IP.BitNet.Layers.ResidualAdd
import IP.BitNet.MemoryMap
import IP.BitNet.Primitives.Rom
import IP.BitNet.Proof.AttentionBitWidth
import IP.BitNet.Proof.BitWidthTheorems
import IP.BitNet.Proof.DotProductCorrectness
import IP.BitNet.Proof.ElemMulCorrectness
import IP.BitNet.Proof.ReLUSqCorrectness
import IP.BitNet.Proof.ResidualCorrectness
import IP.BitNet.Proof.ScaleCorrectness
import IP.BitNet.Proof.SoftmaxCorrectness
import IP.BitNet.SignalHelpers
import IP.BitNet.SoC.Top
import IP.BitNet.Spec.DotProduct
import IP.BitNet.Spec.FixedPoint
import IP.BitNet.Types
import IP.RV32
import IP.RV32.ALU.Compute
import IP.RV32.AMO.Compute
import IP.RV32.AMO.Decode
import IP.RV32.AMO.LRSCAcrossTrap
import IP.RV32.AMO.PendingWrite
import IP.RV32.AMO.Reservation
import IP.RV32.AMO.SC
import IP.RV32.BitNetPeripheral
import IP.RV32.Bus
import IP.RV32.Bus.DMEMWriteMux
import IP.RV32.Bus.Decoder
import IP.RV32.Bus.LoadWidth
import IP.RV32.Bus.PeripheralWE
import IP.RV32.Bus.RdataMux
import IP.RV32.Bus.StoreData
import IP.RV32.Bus.StoreWidth
import IP.RV32.CLINT
import IP.RV32.CLINT.CommitTrapInv
import IP.RV32.CLINT.Decode
import IP.RV32.CLINT.Timer
import IP.RV32.CSR.AddrDecoder
import IP.RV32.CSR.Commit
import IP.RV32.CSR.CommitTrapInv
import IP.RV32.CSR.File
import IP.RV32.CSR.Funct3
import IP.RV32.CSR.MIP
import IP.RV32.CSR.MStatus
import IP.RV32.CSR.MStatusBits
import IP.RV32.CSR.MStatusNext
import IP.RV32.CSR.MipSoft
import IP.RV32.CSR.NewValue
import IP.RV32.CSR.PMPRange
import IP.RV32.CSR.ReadMux
import IP.RV32.CSR.Sstatus
import IP.RV32.CSR.Supervisor
import IP.RV32.CSR.Types
import IP.RV32.Core
import IP.RV32.Decoder.AluControl
import IP.RV32.Decoder.Control
import IP.RV32.Decoder.Fields
import IP.RV32.Decoder.ImmGen
import IP.RV32.Decoder.Opcode
import IP.RV32.Decoder.System
import IP.RV32.Divider
import IP.RV32.JITDebug
import IP.RV32.MMIO.BitNet
import IP.RV32.MMIO.CommitTrapInv
import IP.RV32.MMU.DMiss
import IP.RV32.MMU.FSM
import IP.RV32.MMU.Fill
import IP.RV32.MMU.IfetchFault
import IP.RV32.MMU.NeedTranslate
import IP.RV32.MMU.PA
import IP.RV32.MMU.PTE
import IP.RV32.MMU.PTWAddr
import IP.RV32.MMU.PTWFSM
import IP.RV32.MMU.PTWLatch
import IP.RV32.MMU.PTWReq
import IP.RV32.MMU.Satp
import IP.RV32.MMU.State
import IP.RV32.MMU.TLB
import IP.RV32.MMU.Top
import IP.RV32.Mext.Div
import IP.RV32.Mext.DivPending
import IP.RV32.Mext.Mul
import IP.RV32.Pipeline
import IP.RV32.Pipeline.AbortGuarantee
import IP.RV32.Pipeline.AluResult
import IP.RV32.Pipeline.AluSrc
import IP.RV32.Pipeline.BranchComp
import IP.RV32.Pipeline.DelayReg
import IP.RV32.Pipeline.FlushSquash
import IP.RV32.Pipeline.Forward
import IP.RV32.Pipeline.Hazard
import IP.RV32.Pipeline.IDEXRegInput
import IP.RV32.Pipeline.IFID
import IP.RV32.Pipeline.IFetchSrc
import IP.RV32.Pipeline.IdexLive
import IP.RV32.Pipeline.MMURedirectInv
import IP.RV32.Pipeline.PCNext
import IP.RV32.Pipeline.Regfile
import IP.RV32.Pipeline.RegfileTrapInv
import IP.RV32.Pipeline.SideEffectsTrapInv
import IP.RV32.Pipeline.Stall
import IP.RV32.Pipeline.StoreDuringTrap
import IP.RV32.Pipeline.StoreLoadFwd
import IP.RV32.Pipeline.SuppressEXWB
import IP.RV32.Pipeline.Writeback
import IP.RV32.Privilege.PrivMode
import IP.RV32.SoC
import IP.RV32.Trap
import IP.RV32.Trap.Cause
import IP.RV32.Trap.Delegation
import IP.RV32.Trap.Entry
import IP.RV32.Trap.IRQEnable
import IP.RV32.Trap.TrapPC
import IP.RV32.Trap.TrapTaken
import IP.RV32.Types
import IP.RV32.UART
import IP.RV32.UART.CommitTrapInv
import IP.RV32.UART.Decode
import IP.RV32.UART.ReadMux
import IP.RV32.Verification.BitNetTimingLTL
import IP.RV32.Verification.InductionScaffold
import IP.RV32.Verification.LinuxBootRegression
import Sparkle
import Sparkle.Backend.CSim
import Sparkle.Backend.CudaIntra
import Sparkle.Backend.CudaSim
import Sparkle.Backend.VCD
import Sparkle.Backend.Verilog
import Sparkle.Compiler.DRC
import Sparkle.Compiler.Elab
import Sparkle.Compiler.InlineAttr
import Sparkle.Core.CircuitDo
import Sparkle.Core.CircuitMonad
import Sparkle.Core.Domain
import Sparkle.Core.JIT
import Sparkle.Core.JITLoop
import Sparkle.Core.MulOracle
import Sparkle.Core.MulOracleProof
import Sparkle.Core.OptimizedSim
import Sparkle.Core.Oracle
import Sparkle.Core.OracleSpec
import Sparkle.Core.Signal
import Sparkle.Core.SignalLeavesDerive
import Sparkle.Core.Sim
import Sparkle.Core.SimParallel
import Sparkle.Core.SimPureLean
import Sparkle.Core.SimVerilator
import Sparkle.Core.StateMacro
import Sparkle.Core.Vector
import Sparkle.Core.Wireable
import Sparkle.Data.BitPack
import Sparkle.Display
import Sparkle.Display.Diagram
import Sparkle.Display.Interactive
import Sparkle.Display.Mime
import Sparkle.Display.Synthesise
import Sparkle.IR.AST
import Sparkle.IR.Builder
import Sparkle.IR.Optimize
import Sparkle.IR.RegDedup
import Sparkle.IR.ReorderInvariance
import Sparkle.IR.Semantics
import Sparkle.IR.Specialize
import Sparkle.IR.Type
import Sparkle.IR.ZeroWidth
import Sparkle.Utils.HexLoader
import Sparkle.Verification.ArbiterProps
import Sparkle.Verification.Basic
import Sparkle.Verification.CDCProps
import Sparkle.Verification.CoSim
import Sparkle.Verification.Cost
import Sparkle.Verification.CostCmd
import Sparkle.Verification.CostTargets
import Sparkle.Verification.CounterProps
import Sparkle.Verification.Divider.BitProof
import Sparkle.Verification.Divider.Bridge
import Sparkle.Verification.Divider.Correct
import Sparkle.Verification.Divider.Math
import Sparkle.Verification.Equivalence
import Sparkle.Verification.FixedPointProps
import Sparkle.Verification.ISAProps
import Sparkle.Verification.LoopProps
import Sparkle.Verification.MulProps
import Sparkle.Verification.PipelineProps
import Sparkle.Verification.RV32Props
import Sparkle.Verification.SignalDSLProps
import Sparkle.Verification.Temporal
import SparkleProof.Core
import SparkleProof.Single
import Tools.SVParser
import Tools.SVParser.AST
import Tools.SVParser.Lexer
import Tools.SVParser.Lower
import Tools.SVParser.Macro
import Tools.SVParser.Parser
import Tools.SVParser.Verify
import Tools.VedIRDecEq
import Tools.VedInvocationDom
import Tools.VedMem
import Tools.VedMemOrder
import Tools.VedMemWidth
import Tools.VedStrictAudit
import Tools.VedU1Contract
import Tools.VedU1Entry
import Tools.VedU1Heavy
import Tools.VedU1Iir
import Tools.VedU1Lemmas
import Tools.VedU1LemmasExt1
import Tools.VedU1Loop
import Tools.VedU1LoopXor
import Tools.VedU1MerkleWhnf
import Tools.VedU1MultiSeqLemmas
import Tools.VedU1OrderFast
import Tools.VedU1Packed
import Tools.VedU1RegChain
import Tools.VedU1ScriptSeq
import Tools.VedU1ScriptSeqGen
import Tools.VedU1SmallReg
import Tools.VedU1StructSeq
import Tools.VedU1StructSeqTac
import Tools.VedU1StructSlice
import Tools.VedU1StructWireEqs
import Tools.VedU1StructWires
import Tools.VedU1Table
import Tools.VedU1TableGen
import Tools.VedU1Uns
import Tools.VedU1Wire
import Tools.VedU1WireShare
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

def auditMods : Array (Name × String) := #[(`IP.BitNet, "supplemental"), (`IP.BitNet.Attention.DotProduct, "supplemental"), (`IP.BitNet.Attention.MultiHead, "supplemental"), (`IP.BitNet.Attention.QKVProjection, "supplemental"), (`IP.BitNet.Attention.Quantize, "supplemental"), (`IP.BitNet.Attention.ScoreVMul, "supplemental"), (`IP.BitNet.Attention.Softmax, "supplemental"), (`IP.BitNet.Attention.Top, "supplemental"), (`IP.BitNet.BitLinear.BitWidth, "supplemental"), (`IP.BitNet.BitLinear.Core, "supplemental"), (`IP.BitNet.BitLinear.Dynamic, "supplemental"), (`IP.BitNet.BitLinear.Scale, "supplemental"), (`IP.BitNet.BitLinear.Top, "supplemental"), (`IP.BitNet.Config, "supplemental"), (`IP.BitNet.Layers.ElemMul, "supplemental"), (`IP.BitNet.Layers.FFN, "supplemental"), (`IP.BitNet.Layers.RMSNorm, "supplemental"), (`IP.BitNet.Layers.ReLUSq, "supplemental"), (`IP.BitNet.Layers.ResidualAdd, "supplemental"), (`IP.BitNet.MemoryMap, "supplemental"), (`IP.BitNet.Primitives.Rom, "supplemental"), (`IP.BitNet.Proof.AttentionBitWidth, "supplemental"), (`IP.BitNet.Proof.BitWidthTheorems, "supplemental"), (`IP.BitNet.Proof.DotProductCorrectness, "supplemental"), (`IP.BitNet.Proof.ElemMulCorrectness, "supplemental"), (`IP.BitNet.Proof.ReLUSqCorrectness, "supplemental"), (`IP.BitNet.Proof.ResidualCorrectness, "supplemental"), (`IP.BitNet.Proof.ScaleCorrectness, "supplemental"), (`IP.BitNet.Proof.SoftmaxCorrectness, "supplemental"), (`IP.BitNet.SignalHelpers, "supplemental"), (`IP.BitNet.SoC.Top, "supplemental"), (`IP.BitNet.Spec.DotProduct, "supplemental"), (`IP.BitNet.Spec.FixedPoint, "supplemental"), (`IP.BitNet.Types, "supplemental"), (`IP.RV32, "supplemental"), (`IP.RV32.ALU.Compute, "supplemental"), (`IP.RV32.AMO.Compute, "supplemental"), (`IP.RV32.AMO.Decode, "supplemental"), (`IP.RV32.AMO.LRSCAcrossTrap, "supplemental"), (`IP.RV32.AMO.PendingWrite, "supplemental"), (`IP.RV32.AMO.Reservation, "supplemental"), (`IP.RV32.AMO.SC, "supplemental"), (`IP.RV32.BitNetPeripheral, "supplemental"), (`IP.RV32.Bus, "supplemental"), (`IP.RV32.Bus.DMEMWriteMux, "supplemental"), (`IP.RV32.Bus.Decoder, "supplemental"), (`IP.RV32.Bus.LoadWidth, "supplemental"), (`IP.RV32.Bus.PeripheralWE, "supplemental"), (`IP.RV32.Bus.RdataMux, "supplemental"), (`IP.RV32.Bus.StoreData, "supplemental"), (`IP.RV32.Bus.StoreWidth, "supplemental"), (`IP.RV32.CLINT, "supplemental"), (`IP.RV32.CLINT.CommitTrapInv, "supplemental"), (`IP.RV32.CLINT.Decode, "supplemental"), (`IP.RV32.CLINT.Timer, "supplemental"), (`IP.RV32.CSR.AddrDecoder, "supplemental"), (`IP.RV32.CSR.Commit, "supplemental"), (`IP.RV32.CSR.CommitTrapInv, "supplemental"), (`IP.RV32.CSR.File, "supplemental"), (`IP.RV32.CSR.Funct3, "supplemental"), (`IP.RV32.CSR.MIP, "supplemental"), (`IP.RV32.CSR.MStatus, "supplemental"), (`IP.RV32.CSR.MStatusBits, "supplemental"), (`IP.RV32.CSR.MStatusNext, "supplemental"), (`IP.RV32.CSR.MipSoft, "supplemental"), (`IP.RV32.CSR.NewValue, "supplemental"), (`IP.RV32.CSR.PMPRange, "supplemental"), (`IP.RV32.CSR.ReadMux, "supplemental"), (`IP.RV32.CSR.Sstatus, "supplemental"), (`IP.RV32.CSR.Supervisor, "supplemental"), (`IP.RV32.CSR.Types, "supplemental"), (`IP.RV32.Core, "supplemental"), (`IP.RV32.Decoder.AluControl, "supplemental"), (`IP.RV32.Decoder.Control, "supplemental"), (`IP.RV32.Decoder.Fields, "supplemental"), (`IP.RV32.Decoder.ImmGen, "supplemental"), (`IP.RV32.Decoder.Opcode, "supplemental"), (`IP.RV32.Decoder.System, "supplemental"), (`IP.RV32.Divider, "supplemental"), (`IP.RV32.JITDebug, "supplemental"), (`IP.RV32.MMIO.BitNet, "supplemental"), (`IP.RV32.MMIO.CommitTrapInv, "supplemental"), (`IP.RV32.MMU.DMiss, "supplemental"), (`IP.RV32.MMU.FSM, "supplemental"), (`IP.RV32.MMU.Fill, "supplemental"), (`IP.RV32.MMU.IfetchFault, "supplemental"), (`IP.RV32.MMU.NeedTranslate, "supplemental"), (`IP.RV32.MMU.PA, "supplemental"), (`IP.RV32.MMU.PTE, "supplemental"), (`IP.RV32.MMU.PTWAddr, "supplemental"), (`IP.RV32.MMU.PTWFSM, "supplemental"), (`IP.RV32.MMU.PTWLatch, "supplemental"), (`IP.RV32.MMU.PTWReq, "supplemental"), (`IP.RV32.MMU.Satp, "supplemental"), (`IP.RV32.MMU.State, "supplemental"), (`IP.RV32.MMU.TLB, "supplemental"), (`IP.RV32.MMU.Top, "supplemental"), (`IP.RV32.Mext.Div, "supplemental"), (`IP.RV32.Mext.DivPending, "supplemental"), (`IP.RV32.Mext.Mul, "supplemental"), (`IP.RV32.Pipeline, "supplemental"), (`IP.RV32.Pipeline.AbortGuarantee, "supplemental"), (`IP.RV32.Pipeline.AluResult, "supplemental"), (`IP.RV32.Pipeline.AluSrc, "supplemental"), (`IP.RV32.Pipeline.BranchComp, "supplemental"), (`IP.RV32.Pipeline.DelayReg, "supplemental"), (`IP.RV32.Pipeline.FlushSquash, "supplemental"), (`IP.RV32.Pipeline.Forward, "supplemental"), (`IP.RV32.Pipeline.Hazard, "supplemental"), (`IP.RV32.Pipeline.IDEXRegInput, "supplemental"), (`IP.RV32.Pipeline.IFID, "supplemental"), (`IP.RV32.Pipeline.IFetchSrc, "supplemental"), (`IP.RV32.Pipeline.IdexLive, "supplemental"), (`IP.RV32.Pipeline.MMURedirectInv, "supplemental"), (`IP.RV32.Pipeline.PCNext, "supplemental"), (`IP.RV32.Pipeline.Regfile, "supplemental"), (`IP.RV32.Pipeline.RegfileTrapInv, "supplemental"), (`IP.RV32.Pipeline.SideEffectsTrapInv, "supplemental"), (`IP.RV32.Pipeline.Stall, "supplemental"), (`IP.RV32.Pipeline.StoreDuringTrap, "supplemental"), (`IP.RV32.Pipeline.StoreLoadFwd, "supplemental"), (`IP.RV32.Pipeline.SuppressEXWB, "supplemental"), (`IP.RV32.Pipeline.Writeback, "supplemental"), (`IP.RV32.Privilege.PrivMode, "supplemental"), (`IP.RV32.SoC, "supplemental"), (`IP.RV32.Trap, "supplemental"), (`IP.RV32.Trap.Cause, "supplemental"), (`IP.RV32.Trap.Delegation, "supplemental"), (`IP.RV32.Trap.Entry, "supplemental"), (`IP.RV32.Trap.IRQEnable, "supplemental"), (`IP.RV32.Trap.TrapPC, "supplemental"), (`IP.RV32.Trap.TrapTaken, "supplemental"), (`IP.RV32.Types, "supplemental"), (`IP.RV32.UART, "supplemental"), (`IP.RV32.UART.CommitTrapInv, "supplemental"), (`IP.RV32.UART.Decode, "supplemental"), (`IP.RV32.UART.ReadMux, "supplemental"), (`IP.RV32.Verification.BitNetTimingLTL, "supplemental"), (`IP.RV32.Verification.InductionScaffold, "supplemental"), (`IP.RV32.Verification.LinuxBootRegression, "supplemental"), (`Sparkle, "supplemental"), (`Sparkle.Backend.CSim, "supplemental"), (`Sparkle.Backend.CudaIntra, "supplemental"), (`Sparkle.Backend.CudaSim, "supplemental"), (`Sparkle.Backend.VCD, "supplemental"), (`Sparkle.Backend.Verilog, "supplemental"), (`Sparkle.Compiler.DRC, "supplemental"), (`Sparkle.Compiler.Elab, "supplemental"), (`Sparkle.Compiler.InlineAttr, "supplemental"), (`Sparkle.Core.CircuitDo, "supplemental"), (`Sparkle.Core.CircuitMonad, "supplemental"), (`Sparkle.Core.Domain, "supplemental"), (`Sparkle.Core.JIT, "supplemental"), (`Sparkle.Core.JITLoop, "supplemental"), (`Sparkle.Core.MulOracle, "supplemental"), (`Sparkle.Core.MulOracleProof, "supplemental"), (`Sparkle.Core.OptimizedSim, "supplemental"), (`Sparkle.Core.Oracle, "supplemental"), (`Sparkle.Core.OracleSpec, "supplemental"), (`Sparkle.Core.Signal, "supplemental"), (`Sparkle.Core.SignalLeavesDerive, "supplemental"), (`Sparkle.Core.Sim, "supplemental"), (`Sparkle.Core.SimParallel, "supplemental"), (`Sparkle.Core.SimPureLean, "supplemental"), (`Sparkle.Core.SimVerilator, "supplemental"), (`Sparkle.Core.StateMacro, "supplemental"), (`Sparkle.Core.Vector, "supplemental"), (`Sparkle.Core.Wireable, "supplemental"), (`Sparkle.Data.BitPack, "supplemental"), (`Sparkle.Display, "supplemental"), (`Sparkle.Display.Diagram, "supplemental"), (`Sparkle.Display.Interactive, "supplemental"), (`Sparkle.Display.Mime, "supplemental"), (`Sparkle.Display.Synthesise, "supplemental"), (`Sparkle.IR.AST, "supplemental"), (`Sparkle.IR.Builder, "supplemental"), (`Sparkle.IR.Optimize, "supplemental"), (`Sparkle.IR.RegDedup, "supplemental"), (`Sparkle.IR.ReorderInvariance, "supplemental"), (`Sparkle.IR.Semantics, "supplemental"), (`Sparkle.IR.Specialize, "supplemental"), (`Sparkle.IR.Type, "supplemental"), (`Sparkle.IR.ZeroWidth, "supplemental"), (`Sparkle.Utils.HexLoader, "supplemental"), (`Sparkle.Verification.ArbiterProps, "supplemental"), (`Sparkle.Verification.Basic, "supplemental"), (`Sparkle.Verification.CDCProps, "documented"), (`Sparkle.Verification.CoSim, "supplemental"), (`Sparkle.Verification.Cost, "supplemental"), (`Sparkle.Verification.CostCmd, "supplemental"), (`Sparkle.Verification.CostTargets, "supplemental"), (`Sparkle.Verification.CounterProps, "documented"), (`Sparkle.Verification.Divider.BitProof, "supplemental"), (`Sparkle.Verification.Divider.Bridge, "supplemental"), (`Sparkle.Verification.Divider.Correct, "supplemental"), (`Sparkle.Verification.Divider.Math, "supplemental"), (`Sparkle.Verification.Equivalence, "supplemental"), (`Sparkle.Verification.FixedPointProps, "supplemental"), (`Sparkle.Verification.ISAProps, "documented"), (`Sparkle.Verification.LoopProps, "supplemental"), (`Sparkle.Verification.MulProps, "supplemental"), (`Sparkle.Verification.PipelineProps, "supplemental"), (`Sparkle.Verification.RV32Props, "supplemental"), (`Sparkle.Verification.SignalDSLProps, "supplemental"), (`Sparkle.Verification.Temporal, "supplemental"), (`SparkleProof.Core, "documented"), (`SparkleProof.Single, "documented"), (`Tools.SVParser, "supplemental"), (`Tools.SVParser.AST, "supplemental"), (`Tools.SVParser.Lexer, "supplemental"), (`Tools.SVParser.Lower, "supplemental"), (`Tools.SVParser.Macro, "supplemental"), (`Tools.SVParser.Parser, "supplemental"), (`Tools.SVParser.Verify, "supplemental"), (`Tools.VedIRDecEq, "supplemental"), (`Tools.VedInvocationDom, "supplemental"), (`Tools.VedMem, "supplemental"), (`Tools.VedMemOrder, "supplemental"), (`Tools.VedMemWidth, "supplemental"), (`Tools.VedStrictAudit, "supplemental"), (`Tools.VedU1Contract, "supplemental"), (`Tools.VedU1Entry, "supplemental"), (`Tools.VedU1Heavy, "supplemental"), (`Tools.VedU1Iir, "supplemental"), (`Tools.VedU1Lemmas, "supplemental"), (`Tools.VedU1LemmasExt1, "supplemental"), (`Tools.VedU1Loop, "supplemental"), (`Tools.VedU1LoopXor, "supplemental"), (`Tools.VedU1MerkleWhnf, "supplemental"), (`Tools.VedU1MultiSeqLemmas, "supplemental"), (`Tools.VedU1OrderFast, "supplemental"), (`Tools.VedU1Packed, "supplemental"), (`Tools.VedU1RegChain, "supplemental"), (`Tools.VedU1ScriptSeq, "supplemental"), (`Tools.VedU1ScriptSeqGen, "supplemental"), (`Tools.VedU1SmallReg, "supplemental"), (`Tools.VedU1StructSeq, "supplemental"), (`Tools.VedU1StructSeqTac, "supplemental"), (`Tools.VedU1StructSlice, "supplemental"), (`Tools.VedU1StructWireEqs, "supplemental"), (`Tools.VedU1StructWires, "supplemental"), (`Tools.VedU1Table, "supplemental"), (`Tools.VedU1TableGen, "supplemental"), (`Tools.VedU1Uns, "supplemental"), (`Tools.VedU1Wire, "supplemental"), (`Tools.VedU1WireShare, "supplemental")]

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
  IO.FS.writeFile "$ROOT/tools/lean-hw-audit/test/results_all/sparkle/closure-batch-0.tsv" out
  IO.println s!"AUDITED {n} theorems; crosschecked {checked} vs collectAxioms; mismatches {mismatch}"
