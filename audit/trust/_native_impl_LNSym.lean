import Lean
import Proofs.Experiments.Abs.AbsVCG
import Proofs.Experiments.Abs.AbsVCGTandem
import Proofs.Experiments.AddLoop.AddLoop
import Proofs.Experiments.AddLoop.AddLoopTandem
import Proofs.Experiments.Max.MaxTandem
import Proofs.Experiments.VCGen.AddLoopVCGen
import Proofs.Experiments.VCGen.SHA512VCGen
open Lean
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
  for ax in #[`AbsVCG.partial_correctness._native.bv_decide.ax_1_13, `AbsVCG.partial_correctness._native.bv_decide.ax_1_18, `AbsVCGTandem.correctness._native.bv_decide.ax_1_28, `AbsVCGTandem.correctness._native.bv_decide.ax_1_33, `AddLoop.acc_step._native.bv_decide.ax_1_5, `Aligned_BitVecAdd_64_4._native.bv_decide.ax_1_5, `Aligned_BitVecSub_64_4._native.bv_decide.ax_1_5, `MaxTandem.partial_correctness._native.bv_decide.ax_1_22, `MaxTandem.partial_correctness._native.bv_decide.ax_1_28, `MaxTandem.partial_correctness._native.bv_decide.ax_1_34, `Memory.read_write_bytes_different._native.bv_decide.ax_1_9, `SHA512VCGen.ext_hi._native.bv_decide.ax_1_5, `SHA512VCGen.ext_lo._native.bv_decide.ax_1_5, `SHA512VCGen.ofLanes_eq._native.bv_decide.ax_1_12, `SHA512VCGen.ofLanes_eq._native.bv_decide.ax_1_17, `SHA512VCGen.ofLanes_eq._native.bv_decide.ax_1_22, `SHA512VCGen.ofLanes_eq._native.bv_decide.ax_1_27, `SHA512VCGen.ofLanes_eq._native.bv_decide.ax_1_32, `SHA512VCGen.ofLanes_eq._native.bv_decide.ax_1_37, `SHA512VCGen.ofLanes_eq._native.bv_decide.ax_1_42, `SHA512VCGen.ofLanes_eq._native.bv_decide.ax_1_7, `SHA512VCGen.rev_elems_be._native.bv_decide.ax_1_6, `SHA512VCGen.toBitVec_of_lanes._native.bv_decide.ax_1_6, `_private.Proofs.Experiments.AddLoop.AddLoop.«0».AddLoop.non_zero_one_bit_is_one._native.bv_decide.ax_1_5, `_private.Proofs.Experiments.AddLoop.AddLoopTandem.«0».AddLoopTandem.non_one_bit_is_zero._native.bv_decide.ax_1_5, `binary_vector_op_aux_add_128_simp._native.bv_decide.ax_1_6, `mem_separate_contiguous_regions._native.bv_decide.ax_1_5, `mem_separate_starting_addresses_neq._native.bv_decide.ax_1_5, `sgt_iff_n_eq_v_and_z_eq_0_32._native.bv_decide.ax_1_11, `sgt_iff_n_eq_v_and_z_eq_0_32._native.bv_decide.ax_1_6, `sha512_message_schedule_rule._native.bv_decide.ax_1_8, `sha512h2_rule._native.bv_decide.ax_1_9, `sle_iff_not_n_eq_v_and_z_eq_0_32._native.bv_decide.ax_1_11, `sle_iff_not_n_eq_v_and_z_eq_0_32._native.bv_decide.ax_1_6] do
    let some _ := env.find? ax | IO.println s!"MISSING {ax}"
    let s := cl env ax {}
    let core := [`Init, `Std, `Lean, `Mathlib, `Batteries]
    let hits := s.toList.filter fun c =>
      ((Lean.Compiler.getImplementedBy? env c).isSome || Lean.isExtern env c) &&
      (match env.getModuleIdxFor? c with
       | some i => !core.any (·.isPrefixOf env.header.moduleNames[i.toNat]!)
       | none => false)
    IO.println s!"NATIVE {ax}: closure {s.size} consts; project impl/extern reached: {hits}"
