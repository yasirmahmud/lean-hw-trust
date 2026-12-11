import Lean
import Arm
import Arm.Attr
import Arm.BVDecideEnums
import Arm.BitVec
import Arm.Cfg.Cfg
import Arm.Cosim
import Arm.Decode
import Arm.Decode.BR
import Arm.Decode.DPI
import Arm.Decode.DPR
import Arm.Decode.DPSFP
import Arm.Decode.LDST
import Arm.Exec
import Arm.FromMathlib
import Arm.Insts
import Arm.Insts.BR.Compare_branch
import Arm.Insts.BR.Cond_branch_imm
import Arm.Insts.BR.Hints
import Arm.Insts.BR.Insts
import Arm.Insts.BR.Uncond_branch_imm
import Arm.Insts.BR.Uncond_branch_reg
import Arm.Insts.Common
import Arm.Insts.CosimM
import Arm.Insts.DPI.Add_sub_imm
import Arm.Insts.DPI.Bitfield
import Arm.Insts.DPI.Insts
import Arm.Insts.DPI.Logical_imm
import Arm.Insts.DPI.Move_wide_imm
import Arm.Insts.DPI.PC_rel_addressing
import Arm.Insts.DPR.Add_sub_carry
import Arm.Insts.DPR.Add_sub_shifted_reg
import Arm.Insts.DPR.Conditional_select
import Arm.Insts.DPR.Data_processing_one_source
import Arm.Insts.DPR.Data_processing_three_source
import Arm.Insts.DPR.Data_processing_two_source
import Arm.Insts.DPR.Insts
import Arm.Insts.DPR.Logical_shifted_reg
import Arm.Insts.DPSFP.Advanced_simd_copy
import Arm.Insts.DPSFP.Advanced_simd_extract
import Arm.Insts.DPSFP.Advanced_simd_modified_immediate
import Arm.Insts.DPSFP.Advanced_simd_permute
import Arm.Insts.DPSFP.Advanced_simd_scalar_copy
import Arm.Insts.DPSFP.Advanced_simd_scalar_shift_by_immediate
import Arm.Insts.DPSFP.Advanced_simd_shift_by_immediate
import Arm.Insts.DPSFP.Advanced_simd_table_lookup
import Arm.Insts.DPSFP.Advanced_simd_three_different
import Arm.Insts.DPSFP.Advanced_simd_three_same
import Arm.Insts.DPSFP.Advanced_simd_two_reg_misc
import Arm.Insts.DPSFP.Conversion_between_FP_and_Int
import Arm.Insts.DPSFP.Crypto_aes
import Arm.Insts.DPSFP.Crypto_four_reg
import Arm.Insts.DPSFP.Crypto_three_reg_sha512
import Arm.Insts.DPSFP.Crypto_two_reg_sha512
import Arm.Insts.DPSFP.Insts
import Arm.Insts.LDST.Advanced_simd_multiple_struct
import Arm.Insts.LDST.Insts
import Arm.Insts.LDST.Reg_imm
import Arm.Insts.LDST.Reg_pair
import Arm.Insts.LDST.Reg_unscaled_imm
import Arm.Map
import Arm.Memory.AddressNormalization
import Arm.Memory.Attr
import Arm.Memory.Common
import Arm.Memory.MemOmega
import Arm.Memory.MemoryProofs
import Arm.Memory.Separate
import Arm.Memory.SeparateAutomation
import Arm.Memory.SeparateProofs
import Arm.MinTheory
import Arm.State
import Arm.Syntax
import Arm.Util
import Correctness
import Correctness.ArmSpec
import Correctness.Basic
import Correctness.Correctness
import Correctness.Iterate
import Correctness.VCGen
import Proofs
import Proofs.«AES-GCM».AESGCMEncKernelPre
import Proofs.«AES-GCM».AESGCMEncKernelSym
import Proofs.«AES-GCM».AESHWEncryptSym
import Proofs.«AES-GCM».GCM
import Proofs.«AES-GCM».GCMGmultV8Sym
import Proofs.«AES-GCM».GCMInitV8Pre
import Proofs.«AES-GCM».GCMInitV8Sym
import Proofs.Experiments.Abs.Abs
import Proofs.Experiments.Abs.AbsVCG
import Proofs.Experiments.Abs.AbsVCGTandem
import Proofs.Experiments.AddLoop.AddLoop
import Proofs.Experiments.AddLoop.AddLoopTandem
import Proofs.Experiments.Max.MaxProgram
import Proofs.Experiments.Max.MaxTandem
import Proofs.Experiments.Memcpy.MemCpyVCG
import Proofs.Experiments.MemoryAliasing
import Proofs.Experiments.SHA512MemoryAliasing
import Proofs.Experiments.Summary1
import Proofs.Experiments.VCGen.AddLoopVCGen
import Proofs.Experiments.VCGen.Popcount32VCGen
import Proofs.Experiments.VCGen.SHA512Groups
import Proofs.Experiments.VCGen.SHA512Groups0
import Proofs.Experiments.VCGen.SHA512Groups1
import Proofs.Experiments.VCGen.SHA512Groups2
import Proofs.Experiments.VCGen.SHA512Groups3
import Proofs.Experiments.VCGen.SHA512Rounds
import Proofs.Experiments.VCGen.SHA512VCGen
import Proofs.MultiInsts
import Proofs.Popcount32
import Proofs.Proofs
import Proofs.SHA512.SHA512
import Proofs.SHA512.SHA512BlockSym
import Proofs.SHA512.SHA512Loop
import Proofs.SHA512.SHA512LoopBlocks
import Proofs.SHA512.SHA512Prelude
import Proofs.SHA512.SHA512StepLemmas
import Proofs.SHA512.SHA512Sym
import Proofs.SHA512.SHA512_block_armv8_rules
import Specs
import Specs.AESArm
import Specs.AESCommon
import Specs.AESV8
import Specs.GCM
import Specs.GCMV8
import Specs.SHA512
import Specs.SHA512Common
import Specs.Specs
import Tactics.Aggregate
import Tactics.Attr
import Tactics.BvOmegaBench
import Tactics.CSE
import Tactics.ClearNamed
import Tactics.Common
import Tactics.FetchAndDecode
import Tactics.IntroHyp
import Tactics.Name
import Tactics.PruneUpdates
import Tactics.PruneUpdatesLogic
import Tactics.Rename
import Tactics.Simp
import Tactics.SkipProof
import Tactics.StepThms
import Tactics.Sym
import Tactics.Sym.AxEffects
import Tactics.Sym.Common
import Tactics.Sym.Context
import Tactics.Sym.LCtxSearch
import Tactics.Sym.MemoryEffects
import Tactics.Sym.ProgramInfo
import Tactics.SymBlock
import Tactics.VCGen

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
  let wanted : Array String := #["AbsVCG.partial_correctness._native.bv_decide.ax_1_13", "AbsVCG.partial_correctness._native.bv_decide.ax_1_18", "AbsVCGTandem.correctness._native.bv_decide.ax_1_28", "AbsVCGTandem.correctness._native.bv_decide.ax_1_33", "AddLoop.acc_step._native.bv_decide.ax_1_5", "Aligned_BitVecAdd_64_4._native.bv_decide.ax_1_5", "Aligned_BitVecSub_64_4._native.bv_decide.ax_1_5", "MaxTandem.partial_correctness._native.bv_decide.ax_1_22", "MaxTandem.partial_correctness._native.bv_decide.ax_1_28", "MaxTandem.partial_correctness._native.bv_decide.ax_1_34", "Memory.read_write_bytes_different._native.bv_decide.ax_1_9", "SHA512VCGen.ext_hi._native.bv_decide.ax_1_5", "SHA512VCGen.ext_lo._native.bv_decide.ax_1_5", "SHA512VCGen.ofLanes_eq._native.bv_decide.ax_1_12", "SHA512VCGen.ofLanes_eq._native.bv_decide.ax_1_17", "SHA512VCGen.ofLanes_eq._native.bv_decide.ax_1_22", "SHA512VCGen.ofLanes_eq._native.bv_decide.ax_1_27", "SHA512VCGen.ofLanes_eq._native.bv_decide.ax_1_32", "SHA512VCGen.ofLanes_eq._native.bv_decide.ax_1_37", "SHA512VCGen.ofLanes_eq._native.bv_decide.ax_1_42", "SHA512VCGen.ofLanes_eq._native.bv_decide.ax_1_7", "SHA512VCGen.rev_elems_be._native.bv_decide.ax_1_6", "SHA512VCGen.toBitVec_of_lanes._native.bv_decide.ax_1_6", "_private.Proofs.Experiments.AddLoop.AddLoop.0.AddLoop.non_zero_one_bit_is_one._native.bv_decide.ax_1_5", "_private.Proofs.Experiments.AddLoop.AddLoopTandem.0.AddLoopTandem.non_one_bit_is_zero._native.bv_decide.ax_1_5", "binary_vector_op_aux_add_128_simp._native.bv_decide.ax_1_6", "mem_separate_contiguous_regions._native.bv_decide.ax_1_5", "mem_separate_starting_addresses_neq._native.bv_decide.ax_1_5", "sgt_iff_n_eq_v_and_z_eq_0_32._native.bv_decide.ax_1_11", "sgt_iff_n_eq_v_and_z_eq_0_32._native.bv_decide.ax_1_6", "sha512_message_schedule_rule._native.bv_decide.ax_1_8", "sha512h2_rule._native.bv_decide.ax_1_9", "sle_iff_not_n_eq_v_and_z_eq_0_32._native.bv_decide.ax_1_11", "sle_iff_not_n_eq_v_and_z_eq_0_32._native.bv_decide.ax_1_6"]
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
  IO.FS.writeFile "$ROOT/tools/lean-hw-audit/test/results/LNSym/native-batch-0.tsv" out
