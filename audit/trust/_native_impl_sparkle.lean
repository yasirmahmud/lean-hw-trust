import Lean
import Sparkle.Verification.Divider.Correct
import Sparkle.Verification.PipelineProps
import Sparkle.Verification.RV32Props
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
  for ax in #[`Sparkle.Verification.Divider.Correct.div_intmin_div_neg1._native.native_decide.ax_1_1, `Sparkle.Verification.Divider.Correct.divu_by_zero._native.native_decide.ax_1_1, `Sparkle.Verification.Divider.Correct.rem_intmin_rem_neg1._native.native_decide.ax_1_1, `Sparkle.Verification.Divider.Correct.remu_by_zero._native.native_decide.ax_1_1, `Sparkle.Verification.PipelineProps.branch_no_regwrite._native.native_decide.ax_1_1, `Sparkle.Verification.PipelineProps.load_alu_is_add._native.native_decide.ax_1_1, `Sparkle.Verification.PipelineProps.store_no_regwrite._native.native_decide.ax_1_1, `Sparkle.Verification.RV32Props.alu_no_mem._native.native_decide.ax_1_1, `Sparkle.Verification.RV32Props.alu_no_mem._native.native_decide.ax_1_2, `Sparkle.Verification.RV32Props.aluop_roundtrip._native.native_decide.ax_1_1, `Sparkle.Verification.RV32Props.aluop_roundtrip._native.native_decide.ax_1_10, `Sparkle.Verification.RV32Props.aluop_roundtrip._native.native_decide.ax_1_11, `Sparkle.Verification.RV32Props.aluop_roundtrip._native.native_decide.ax_1_2, `Sparkle.Verification.RV32Props.aluop_roundtrip._native.native_decide.ax_1_3, `Sparkle.Verification.RV32Props.aluop_roundtrip._native.native_decide.ax_1_4, `Sparkle.Verification.RV32Props.aluop_roundtrip._native.native_decide.ax_1_5, `Sparkle.Verification.RV32Props.aluop_roundtrip._native.native_decide.ax_1_6, `Sparkle.Verification.RV32Props.aluop_roundtrip._native.native_decide.ax_1_7, `Sparkle.Verification.RV32Props.aluop_roundtrip._native.native_decide.ax_1_8, `Sparkle.Verification.RV32Props.aluop_roundtrip._native.native_decide.ax_1_9, `Sparkle.Verification.RV32Props.branch_sets_branch._native.native_decide.ax_1_1, `Sparkle.Verification.RV32Props.jal_sets_jump._native.native_decide.ax_1_1, `Sparkle.Verification.RV32Props.load_enables_memread._native.native_decide.ax_1_1, `Sparkle.Verification.RV32Props.load_no_memwrite._native.native_decide.ax_1_1, `Sparkle.Verification.RV32Props.lui_uses_pass._native.native_decide.ax_1_1, `Sparkle.Verification.RV32Props.opcode_roundtrip._native.native_decide.ax_1_1, `Sparkle.Verification.RV32Props.opcode_roundtrip._native.native_decide.ax_1_10, `Sparkle.Verification.RV32Props.opcode_roundtrip._native.native_decide.ax_1_11, `Sparkle.Verification.RV32Props.opcode_roundtrip._native.native_decide.ax_1_2, `Sparkle.Verification.RV32Props.opcode_roundtrip._native.native_decide.ax_1_3, `Sparkle.Verification.RV32Props.opcode_roundtrip._native.native_decide.ax_1_4, `Sparkle.Verification.RV32Props.opcode_roundtrip._native.native_decide.ax_1_5, `Sparkle.Verification.RV32Props.opcode_roundtrip._native.native_decide.ax_1_6, `Sparkle.Verification.RV32Props.opcode_roundtrip._native.native_decide.ax_1_7, `Sparkle.Verification.RV32Props.opcode_roundtrip._native.native_decide.ax_1_8, `Sparkle.Verification.RV32Props.opcode_roundtrip._native.native_decide.ax_1_9, `Sparkle.Verification.RV32Props.store_enables_memwrite._native.native_decide.ax_1_1, `Sparkle.Verification.RV32Props.store_no_regwrite._native.native_decide.ax_1_1] do
    let some _ := env.find? ax | IO.println s!"MISSING {ax}"
    let s := cl env ax {}
    let core := [`Init, `Std, `Lean, `Mathlib, `Batteries]
    let hits := s.toList.filter fun c =>
      ((Lean.Compiler.getImplementedBy? env c).isSome || Lean.isExtern env c) &&
      (match env.getModuleIdxFor? c with
       | some i => !core.any (·.isPrefixOf env.header.moduleNames[i.toNat]!)
       | none => false)
    IO.println s!"NATIVE {ax}: closure {s.size} consts; project impl/extern reached: {hits}"
