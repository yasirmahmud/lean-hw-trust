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

def auditMods : Array (Name × String) := #[(`Arm, "supplemental"), (`Arm.Attr, "supplemental"), (`Arm.BVDecideEnums, "supplemental"), (`Arm.BitVec, "supplemental"), (`Arm.Cfg.Cfg, "supplemental"), (`Arm.Cosim, "supplemental"), (`Arm.Decode, "supplemental"), (`Arm.Decode.BR, "supplemental"), (`Arm.Decode.DPI, "supplemental"), (`Arm.Decode.DPR, "supplemental"), (`Arm.Decode.DPSFP, "supplemental"), (`Arm.Decode.LDST, "supplemental"), (`Arm.Exec, "supplemental"), (`Arm.FromMathlib, "supplemental"), (`Arm.Insts, "supplemental"), (`Arm.Insts.BR.Compare_branch, "supplemental"), (`Arm.Insts.BR.Cond_branch_imm, "supplemental"), (`Arm.Insts.BR.Hints, "supplemental"), (`Arm.Insts.BR.Insts, "supplemental"), (`Arm.Insts.BR.Uncond_branch_imm, "supplemental"), (`Arm.Insts.BR.Uncond_branch_reg, "supplemental"), (`Arm.Insts.Common, "supplemental"), (`Arm.Insts.CosimM, "supplemental"), (`Arm.Insts.DPI.Add_sub_imm, "supplemental"), (`Arm.Insts.DPI.Bitfield, "supplemental"), (`Arm.Insts.DPI.Insts, "supplemental"), (`Arm.Insts.DPI.Logical_imm, "supplemental"), (`Arm.Insts.DPI.Move_wide_imm, "supplemental"), (`Arm.Insts.DPI.PC_rel_addressing, "supplemental"), (`Arm.Insts.DPR.Add_sub_carry, "supplemental"), (`Arm.Insts.DPR.Add_sub_shifted_reg, "supplemental"), (`Arm.Insts.DPR.Conditional_select, "supplemental"), (`Arm.Insts.DPR.Data_processing_one_source, "supplemental"), (`Arm.Insts.DPR.Data_processing_three_source, "supplemental"), (`Arm.Insts.DPR.Data_processing_two_source, "supplemental"), (`Arm.Insts.DPR.Insts, "supplemental"), (`Arm.Insts.DPR.Logical_shifted_reg, "supplemental"), (`Arm.Insts.DPSFP.Advanced_simd_copy, "supplemental"), (`Arm.Insts.DPSFP.Advanced_simd_extract, "supplemental"), (`Arm.Insts.DPSFP.Advanced_simd_modified_immediate, "supplemental"), (`Arm.Insts.DPSFP.Advanced_simd_permute, "supplemental"), (`Arm.Insts.DPSFP.Advanced_simd_scalar_copy, "supplemental"), (`Arm.Insts.DPSFP.Advanced_simd_scalar_shift_by_immediate, "supplemental"), (`Arm.Insts.DPSFP.Advanced_simd_shift_by_immediate, "supplemental"), (`Arm.Insts.DPSFP.Advanced_simd_table_lookup, "supplemental"), (`Arm.Insts.DPSFP.Advanced_simd_three_different, "supplemental"), (`Arm.Insts.DPSFP.Advanced_simd_three_same, "supplemental"), (`Arm.Insts.DPSFP.Advanced_simd_two_reg_misc, "supplemental"), (`Arm.Insts.DPSFP.Conversion_between_FP_and_Int, "supplemental"), (`Arm.Insts.DPSFP.Crypto_aes, "supplemental"), (`Arm.Insts.DPSFP.Crypto_four_reg, "supplemental"), (`Arm.Insts.DPSFP.Crypto_three_reg_sha512, "supplemental"), (`Arm.Insts.DPSFP.Crypto_two_reg_sha512, "supplemental"), (`Arm.Insts.DPSFP.Insts, "supplemental"), (`Arm.Insts.LDST.Advanced_simd_multiple_struct, "supplemental"), (`Arm.Insts.LDST.Insts, "supplemental"), (`Arm.Insts.LDST.Reg_imm, "supplemental"), (`Arm.Insts.LDST.Reg_pair, "supplemental"), (`Arm.Insts.LDST.Reg_unscaled_imm, "supplemental"), (`Arm.Map, "supplemental"), (`Arm.Memory.AddressNormalization, "supplemental"), (`Arm.Memory.Attr, "supplemental"), (`Arm.Memory.Common, "supplemental"), (`Arm.Memory.MemOmega, "supplemental"), (`Arm.Memory.MemoryProofs, "supplemental"), (`Arm.Memory.Separate, "supplemental"), (`Arm.Memory.SeparateAutomation, "supplemental"), (`Arm.Memory.SeparateProofs, "supplemental"), (`Arm.MinTheory, "supplemental"), (`Arm.State, "supplemental"), (`Arm.Syntax, "supplemental"), (`Arm.Util, "supplemental"), (`Correctness, "documented"), (`Correctness.ArmSpec, "documented"), (`Correctness.Basic, "documented"), (`Correctness.Correctness, "documented"), (`Correctness.Iterate, "documented"), (`Correctness.VCGen, "documented"), (`Proofs, "documented"), (`Proofs.«AES-GCM».AESGCMEncKernelPre, "documented"), (`Proofs.«AES-GCM».AESGCMEncKernelSym, "documented"), (`Proofs.«AES-GCM».AESHWEncryptSym, "documented"), (`Proofs.«AES-GCM».GCM, "documented"), (`Proofs.«AES-GCM».GCMGmultV8Sym, "documented"), (`Proofs.«AES-GCM».GCMInitV8Pre, "documented"), (`Proofs.«AES-GCM».GCMInitV8Sym, "documented"), (`Proofs.Experiments.Abs.Abs, "documented"), (`Proofs.Experiments.Abs.AbsVCG, "documented"), (`Proofs.Experiments.Abs.AbsVCGTandem, "documented"), (`Proofs.Experiments.AddLoop.AddLoop, "documented"), (`Proofs.Experiments.AddLoop.AddLoopTandem, "documented"), (`Proofs.Experiments.Max.MaxProgram, "documented"), (`Proofs.Experiments.Max.MaxTandem, "documented"), (`Proofs.Experiments.Memcpy.MemCpyVCG, "documented"), (`Proofs.Experiments.MemoryAliasing, "documented"), (`Proofs.Experiments.SHA512MemoryAliasing, "documented"), (`Proofs.Experiments.Summary1, "documented"), (`Proofs.Experiments.VCGen.AddLoopVCGen, "documented"), (`Proofs.Experiments.VCGen.Popcount32VCGen, "documented"), (`Proofs.Experiments.VCGen.SHA512Groups, "documented"), (`Proofs.Experiments.VCGen.SHA512Groups0, "documented"), (`Proofs.Experiments.VCGen.SHA512Groups1, "documented"), (`Proofs.Experiments.VCGen.SHA512Groups2, "documented"), (`Proofs.Experiments.VCGen.SHA512Groups3, "documented"), (`Proofs.Experiments.VCGen.SHA512Rounds, "documented"), (`Proofs.Experiments.VCGen.SHA512VCGen, "documented"), (`Proofs.MultiInsts, "documented"), (`Proofs.Popcount32, "documented"), (`Proofs.Proofs, "documented"), (`Proofs.SHA512.SHA512, "documented"), (`Proofs.SHA512.SHA512BlockSym, "documented"), (`Proofs.SHA512.SHA512Loop, "documented"), (`Proofs.SHA512.SHA512LoopBlocks, "documented"), (`Proofs.SHA512.SHA512Prelude, "documented"), (`Proofs.SHA512.SHA512StepLemmas, "documented"), (`Proofs.SHA512.SHA512Sym, "documented"), (`Proofs.SHA512.SHA512_block_armv8_rules, "documented"), (`Specs, "documented"), (`Specs.AESArm, "documented"), (`Specs.AESCommon, "documented"), (`Specs.AESV8, "documented"), (`Specs.GCM, "documented"), (`Specs.GCMV8, "documented"), (`Specs.SHA512, "documented"), (`Specs.SHA512Common, "documented"), (`Specs.Specs, "documented"), (`Tactics.Aggregate, "supplemental"), (`Tactics.Attr, "supplemental"), (`Tactics.BvOmegaBench, "supplemental"), (`Tactics.CSE, "supplemental"), (`Tactics.ClearNamed, "supplemental"), (`Tactics.Common, "supplemental"), (`Tactics.FetchAndDecode, "supplemental"), (`Tactics.IntroHyp, "supplemental"), (`Tactics.Name, "supplemental"), (`Tactics.PruneUpdates, "supplemental"), (`Tactics.PruneUpdatesLogic, "supplemental"), (`Tactics.Rename, "supplemental"), (`Tactics.Simp, "supplemental"), (`Tactics.SkipProof, "supplemental"), (`Tactics.StepThms, "supplemental"), (`Tactics.Sym, "supplemental"), (`Tactics.Sym.AxEffects, "supplemental"), (`Tactics.Sym.Common, "supplemental"), (`Tactics.Sym.Context, "supplemental"), (`Tactics.Sym.LCtxSearch, "supplemental"), (`Tactics.Sym.MemoryEffects, "supplemental"), (`Tactics.Sym.ProgramInfo, "supplemental"), (`Tactics.SymBlock, "supplemental"), (`Tactics.VCGen, "supplemental")]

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
  IO.FS.writeFile "$ROOT/tools/lean-hw-audit/test/results/LNSym/closure-batch-0.tsv" out
  IO.println s!"AUDITED {n} theorems; crosschecked {checked} vs collectAxioms; mismatches {mismatch}"
