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
  let wanted : Array String := #["Sparkle.Verification.Divider.Correct.div_intmin_div_neg1._native.native_decide.ax_1_1", "Sparkle.Verification.Divider.Correct.divu_by_zero._native.native_decide.ax_1_1", "Sparkle.Verification.Divider.Correct.rem_intmin_rem_neg1._native.native_decide.ax_1_1", "Sparkle.Verification.Divider.Correct.remu_by_zero._native.native_decide.ax_1_1", "Sparkle.Verification.PipelineProps.branch_no_regwrite._native.native_decide.ax_1_1", "Sparkle.Verification.PipelineProps.load_alu_is_add._native.native_decide.ax_1_1", "Sparkle.Verification.PipelineProps.store_no_regwrite._native.native_decide.ax_1_1", "Sparkle.Verification.RV32Props.alu_no_mem._native.native_decide.ax_1_1", "Sparkle.Verification.RV32Props.alu_no_mem._native.native_decide.ax_1_2", "Sparkle.Verification.RV32Props.aluop_roundtrip._native.native_decide.ax_1_1", "Sparkle.Verification.RV32Props.aluop_roundtrip._native.native_decide.ax_1_10", "Sparkle.Verification.RV32Props.aluop_roundtrip._native.native_decide.ax_1_11", "Sparkle.Verification.RV32Props.aluop_roundtrip._native.native_decide.ax_1_2", "Sparkle.Verification.RV32Props.aluop_roundtrip._native.native_decide.ax_1_3", "Sparkle.Verification.RV32Props.aluop_roundtrip._native.native_decide.ax_1_4", "Sparkle.Verification.RV32Props.aluop_roundtrip._native.native_decide.ax_1_5", "Sparkle.Verification.RV32Props.aluop_roundtrip._native.native_decide.ax_1_6", "Sparkle.Verification.RV32Props.aluop_roundtrip._native.native_decide.ax_1_7", "Sparkle.Verification.RV32Props.aluop_roundtrip._native.native_decide.ax_1_8", "Sparkle.Verification.RV32Props.aluop_roundtrip._native.native_decide.ax_1_9", "Sparkle.Verification.RV32Props.branch_sets_branch._native.native_decide.ax_1_1", "Sparkle.Verification.RV32Props.jal_sets_jump._native.native_decide.ax_1_1", "Sparkle.Verification.RV32Props.load_enables_memread._native.native_decide.ax_1_1", "Sparkle.Verification.RV32Props.load_no_memwrite._native.native_decide.ax_1_1", "Sparkle.Verification.RV32Props.lui_uses_pass._native.native_decide.ax_1_1", "Sparkle.Verification.RV32Props.opcode_roundtrip._native.native_decide.ax_1_1", "Sparkle.Verification.RV32Props.opcode_roundtrip._native.native_decide.ax_1_10", "Sparkle.Verification.RV32Props.opcode_roundtrip._native.native_decide.ax_1_11", "Sparkle.Verification.RV32Props.opcode_roundtrip._native.native_decide.ax_1_2", "Sparkle.Verification.RV32Props.opcode_roundtrip._native.native_decide.ax_1_3", "Sparkle.Verification.RV32Props.opcode_roundtrip._native.native_decide.ax_1_4", "Sparkle.Verification.RV32Props.opcode_roundtrip._native.native_decide.ax_1_5", "Sparkle.Verification.RV32Props.opcode_roundtrip._native.native_decide.ax_1_6", "Sparkle.Verification.RV32Props.opcode_roundtrip._native.native_decide.ax_1_7", "Sparkle.Verification.RV32Props.opcode_roundtrip._native.native_decide.ax_1_8", "Sparkle.Verification.RV32Props.opcode_roundtrip._native.native_decide.ax_1_9", "Sparkle.Verification.RV32Props.store_enables_memwrite._native.native_decide.ax_1_1", "Sparkle.Verification.RV32Props.store_no_regwrite._native.native_decide.ax_1_1"]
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
  IO.FS.writeFile "$ROOT/tools/lean-hw-audit/test/results_all/sparkle/native-batch-0.tsv" out
