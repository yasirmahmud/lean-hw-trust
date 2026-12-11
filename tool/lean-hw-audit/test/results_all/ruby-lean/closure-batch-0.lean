import Lean
import BirdMeertens
import BirdMeertens.Adder
import BirdMeertens.CRC
import BirdMeertens.Kadane
import BirdMeertens.Sorters
import Ruby
import Ruby.Combinators
import Ruby.Core
import Ruby.Latency
import Ruby.Layout
import Ruby.Netlist
import Ruby.NetlistLayout
import Ruby.NetlistSemantics
import Ruby.Shape
import Ruby.Sorter.Cell
import Ruby.Sorter.CellProof
import Ruby.Sorter.Correctness
import Ruby.Sorter.Layout
import Ruby.Sorting
import Ruby.Sorting.Derivation
import Ruby.Sorting.Laws
import Ruby.Sorting.Merge
import Ruby.Sorting.Networks
import Ruby.Sorting.Periodic
import Ruby.Sorting.Refinement
import Ruby.Sorting.ZeroOne
import Ruby.Summary
import Ruby.SystemVerilog
import Ruby.Vec
import SquareOfSum
import SquareofSumAristotle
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

def auditMods : Array (Name × String) := #[(`BirdMeertens, "documented"), (`BirdMeertens.Adder, "documented"), (`BirdMeertens.CRC, "documented"), (`BirdMeertens.Kadane, "documented"), (`BirdMeertens.Sorters, "documented"), (`Ruby, "documented"), (`Ruby.Combinators, "documented"), (`Ruby.Core, "documented"), (`Ruby.Latency, "documented"), (`Ruby.Layout, "documented"), (`Ruby.Netlist, "documented"), (`Ruby.NetlistLayout, "documented"), (`Ruby.NetlistSemantics, "documented"), (`Ruby.Shape, "documented"), (`Ruby.Sorter.Cell, "documented"), (`Ruby.Sorter.CellProof, "documented"), (`Ruby.Sorter.Correctness, "documented"), (`Ruby.Sorter.Layout, "documented"), (`Ruby.Sorting, "documented"), (`Ruby.Sorting.Derivation, "documented"), (`Ruby.Sorting.Laws, "documented"), (`Ruby.Sorting.Merge, "documented"), (`Ruby.Sorting.Networks, "documented"), (`Ruby.Sorting.Periodic, "documented"), (`Ruby.Sorting.Refinement, "documented"), (`Ruby.Sorting.ZeroOne, "documented"), (`Ruby.Summary, "documented"), (`Ruby.SystemVerilog, "documented"), (`Ruby.Vec, "documented"), (`SquareOfSum, "documented"), (`SquareofSumAristotle, "documented")]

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
  IO.FS.writeFile "$ROOT/tools/lean-hw-audit/test/results_all/ruby-lean/closure-batch-0.tsv" out
  IO.println s!"AUDITED {n} theorems; crosschecked {checked} vs collectAxioms; mismatches {mismatch}"
