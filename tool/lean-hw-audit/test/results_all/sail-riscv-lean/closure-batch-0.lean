import Lean
import LeanRV64D
import LeanRV64D.AddrChecks
import LeanRV64D.AextTypes
import LeanRV64D.Arith
import LeanRV64D.Arithmetic
import LeanRV64D.BaseInsts
import LeanRV64D.Callbacks
import LeanRV64D.Callbacks0
import LeanRV64D.CfiTypes
import LeanRV64D.Classify
import LeanRV64D.Common
import LeanRV64D.Common0
import LeanRV64D.DecBits
import LeanRV64D.DecodeExt
import LeanRV64D.Defs
import LeanRV64D.DextInsts
import LeanRV64D.Errors
import LeanRV64D.ExtRegs
import LeanRV64D.FakeReal
import LeanRV64D.FdextRegs
import LeanRV64D.Fetch
import LeanRV64D.FetchRvfi
import LeanRV64D.FextInsts
import LeanRV64D.Flen
import LeanRV64D.FloatClassify
import LeanRV64D.Flow
import LeanRV64D.FregType
import LeanRV64D.HexBits
import LeanRV64D.HexBitsSigned
import LeanRV64D.Inf
import LeanRV64D.InstsBegin
import LeanRV64D.InstsEnd
import LeanRV64D.InterruptRegs
import LeanRV64D.IsaVersion
import LeanRV64D.LeanRV64D
import LeanRV64D.Main
import LeanRV64D.Mapping
import LeanRV64D.Mem
import LeanRV64D.MemAddrtype
import LeanRV64D.MemMetadata
import LeanRV64D.MemTypeUtils
import LeanRV64D.MemUtils
import LeanRV64D.MextInsts
import LeanRV64D.Model
import LeanRV64D.Nan
import LeanRV64D.Normal
import LeanRV64D.PcAccess
import LeanRV64D.PhysMemInterface
import LeanRV64D.Platform
import LeanRV64D.PlatformConfig
import LeanRV64D.PmTypes
import LeanRV64D.PmUtils
import LeanRV64D.Pma
import LeanRV64D.PmpControl
import LeanRV64D.PmpRegs
import LeanRV64D.Prelude
import LeanRV64D.RangeUtil
import LeanRV64D.ReadWriteV1
import LeanRV64D.RegType
import LeanRV64D.Regs
import LeanRV64D.RiscvExtras
import LeanRV64D.RvfiDii
import LeanRV64D.Sign
import LeanRV64D.SimpleInterruptGenerator
import LeanRV64D.Smcntrpmf
import LeanRV64D.SpecializationV1
import LeanRV64D.SplitAccessUtils
import LeanRV64D.Ssqosid
import LeanRV64D.StateenAccessChecks
import LeanRV64D.StateenRegs
import LeanRV64D.Step
import LeanRV64D.StepCommon
import LeanRV64D.StepExt
import LeanRV64D.SysControl
import LeanRV64D.SysExceptions
import LeanRV64D.SysRegs
import LeanRV64D.Types
import LeanRV64D.TypesExt
import LeanRV64D.TypesKext
import LeanRV64D.ValidateConfig
import LeanRV64D.Vector
import LeanRV64D.VextArithInsts
import LeanRV64D.VextControl
import LeanRV64D.VextFpInsts
import LeanRV64D.VextFpRedInsts
import LeanRV64D.VextFpUtilsInsts
import LeanRV64D.VextFpVmInsts
import LeanRV64D.VextMaskInsts
import LeanRV64D.VextMemInsts
import LeanRV64D.VextRedInsts
import LeanRV64D.VextRegs
import LeanRV64D.VextTypes
import LeanRV64D.VextUtilsInsts
import LeanRV64D.VextVmInsts
import LeanRV64D.VextVsetInsts
import LeanRV64D.Vlen
import LeanRV64D.Vmem
import LeanRV64D.VmemPte
import LeanRV64D.VmemPtw
import LeanRV64D.VmemTlb
import LeanRV64D.VmemTypes
import LeanRV64D.VmemUtils
import LeanRV64D.Xlen
import LeanRV64D.ZaamoInsts
import LeanRV64D.ZawrsInsts
import LeanRV64D.Zero
import LeanRV64D.ZfaInsts
import LeanRV64D.ZfbfminUtils
import LeanRV64D.ZfhInsts
import LeanRV64D.ZibiInsts
import LeanRV64D.ZicbomInsts
import LeanRV64D.ZicbopInsts
import LeanRV64D.ZicfilpInsts
import LeanRV64D.ZicfilpRegs
import LeanRV64D.ZicfissInsts
import LeanRV64D.ZicondInsts
import LeanRV64D.ZicsrInsts
import LeanRV64D.ZihintntlTypes
import LeanRV64D.Zihpm
import LeanRV64D.ZkrControl
import LeanRV64D.ZvabdInsts
import LeanRV64D.ZvkUtils
import LeanRV64D.ZvknedInsts
import LeanRV64D.ZvknhabInsts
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

def auditMods : Array (Name × String) := #[(`LeanRV64D, "documented"), (`LeanRV64D.AddrChecks, "documented"), (`LeanRV64D.AextTypes, "documented"), (`LeanRV64D.Arith, "documented"), (`LeanRV64D.Arithmetic, "documented"), (`LeanRV64D.BaseInsts, "documented"), (`LeanRV64D.Callbacks, "documented"), (`LeanRV64D.Callbacks0, "documented"), (`LeanRV64D.CfiTypes, "documented"), (`LeanRV64D.Classify, "documented"), (`LeanRV64D.Common, "documented"), (`LeanRV64D.Common0, "documented"), (`LeanRV64D.DecBits, "documented"), (`LeanRV64D.DecodeExt, "documented"), (`LeanRV64D.Defs, "documented"), (`LeanRV64D.DextInsts, "documented"), (`LeanRV64D.Errors, "documented"), (`LeanRV64D.ExtRegs, "documented"), (`LeanRV64D.FakeReal, "documented"), (`LeanRV64D.FdextRegs, "documented"), (`LeanRV64D.Fetch, "documented"), (`LeanRV64D.FetchRvfi, "documented"), (`LeanRV64D.FextInsts, "documented"), (`LeanRV64D.Flen, "documented"), (`LeanRV64D.FloatClassify, "documented"), (`LeanRV64D.Flow, "documented"), (`LeanRV64D.FregType, "documented"), (`LeanRV64D.HexBits, "documented"), (`LeanRV64D.HexBitsSigned, "documented"), (`LeanRV64D.Inf, "documented"), (`LeanRV64D.InstsBegin, "documented"), (`LeanRV64D.InstsEnd, "documented"), (`LeanRV64D.InterruptRegs, "documented"), (`LeanRV64D.IsaVersion, "documented"), (`LeanRV64D.LeanRV64D, "documented"), (`LeanRV64D.Main, "documented"), (`LeanRV64D.Mapping, "documented"), (`LeanRV64D.Mem, "documented"), (`LeanRV64D.MemAddrtype, "documented"), (`LeanRV64D.MemMetadata, "documented"), (`LeanRV64D.MemTypeUtils, "documented"), (`LeanRV64D.MemUtils, "documented"), (`LeanRV64D.MextInsts, "documented"), (`LeanRV64D.Model, "documented"), (`LeanRV64D.Nan, "documented"), (`LeanRV64D.Normal, "documented"), (`LeanRV64D.PcAccess, "documented"), (`LeanRV64D.PhysMemInterface, "documented"), (`LeanRV64D.Platform, "documented"), (`LeanRV64D.PlatformConfig, "documented"), (`LeanRV64D.PmTypes, "documented"), (`LeanRV64D.PmUtils, "documented"), (`LeanRV64D.Pma, "documented"), (`LeanRV64D.PmpControl, "documented"), (`LeanRV64D.PmpRegs, "documented"), (`LeanRV64D.Prelude, "documented"), (`LeanRV64D.RangeUtil, "documented"), (`LeanRV64D.ReadWriteV1, "documented"), (`LeanRV64D.RegType, "documented"), (`LeanRV64D.Regs, "documented"), (`LeanRV64D.RiscvExtras, "documented"), (`LeanRV64D.RvfiDii, "documented"), (`LeanRV64D.Sign, "documented"), (`LeanRV64D.SimpleInterruptGenerator, "documented"), (`LeanRV64D.Smcntrpmf, "documented"), (`LeanRV64D.SpecializationV1, "documented"), (`LeanRV64D.SplitAccessUtils, "documented"), (`LeanRV64D.Ssqosid, "documented"), (`LeanRV64D.StateenAccessChecks, "documented"), (`LeanRV64D.StateenRegs, "documented"), (`LeanRV64D.Step, "documented"), (`LeanRV64D.StepCommon, "documented"), (`LeanRV64D.StepExt, "documented"), (`LeanRV64D.SysControl, "documented"), (`LeanRV64D.SysExceptions, "documented"), (`LeanRV64D.SysRegs, "documented"), (`LeanRV64D.Types, "documented"), (`LeanRV64D.TypesExt, "documented"), (`LeanRV64D.TypesKext, "documented"), (`LeanRV64D.ValidateConfig, "documented"), (`LeanRV64D.Vector, "documented"), (`LeanRV64D.VextArithInsts, "documented"), (`LeanRV64D.VextControl, "documented"), (`LeanRV64D.VextFpInsts, "documented"), (`LeanRV64D.VextFpRedInsts, "documented"), (`LeanRV64D.VextFpUtilsInsts, "documented"), (`LeanRV64D.VextFpVmInsts, "documented"), (`LeanRV64D.VextMaskInsts, "documented"), (`LeanRV64D.VextMemInsts, "documented"), (`LeanRV64D.VextRedInsts, "documented"), (`LeanRV64D.VextRegs, "documented"), (`LeanRV64D.VextTypes, "documented"), (`LeanRV64D.VextUtilsInsts, "documented"), (`LeanRV64D.VextVmInsts, "documented"), (`LeanRV64D.VextVsetInsts, "documented"), (`LeanRV64D.Vlen, "documented"), (`LeanRV64D.Vmem, "documented"), (`LeanRV64D.VmemPte, "documented"), (`LeanRV64D.VmemPtw, "documented"), (`LeanRV64D.VmemTlb, "documented"), (`LeanRV64D.VmemTypes, "documented"), (`LeanRV64D.VmemUtils, "documented"), (`LeanRV64D.Xlen, "documented"), (`LeanRV64D.ZaamoInsts, "documented"), (`LeanRV64D.ZawrsInsts, "documented"), (`LeanRV64D.Zero, "documented"), (`LeanRV64D.ZfaInsts, "documented"), (`LeanRV64D.ZfbfminUtils, "documented"), (`LeanRV64D.ZfhInsts, "documented"), (`LeanRV64D.ZibiInsts, "documented"), (`LeanRV64D.ZicbomInsts, "documented"), (`LeanRV64D.ZicbopInsts, "documented"), (`LeanRV64D.ZicfilpInsts, "documented"), (`LeanRV64D.ZicfilpRegs, "documented"), (`LeanRV64D.ZicfissInsts, "documented"), (`LeanRV64D.ZicondInsts, "documented"), (`LeanRV64D.ZicsrInsts, "documented"), (`LeanRV64D.ZihintntlTypes, "documented"), (`LeanRV64D.Zihpm, "documented"), (`LeanRV64D.ZkrControl, "documented"), (`LeanRV64D.ZvabdInsts, "documented"), (`LeanRV64D.ZvkUtils, "documented"), (`LeanRV64D.ZvknedInsts, "documented"), (`LeanRV64D.ZvknhabInsts, "documented")]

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
  IO.FS.writeFile "$ROOT/tools/lean-hw-audit/test/results_all/sail-riscv-lean/closure-batch-0.tsv" out
  IO.println s!"AUDITED {n} theorems; crosschecked {checked} vs collectAxioms; mismatches {mismatch}"
