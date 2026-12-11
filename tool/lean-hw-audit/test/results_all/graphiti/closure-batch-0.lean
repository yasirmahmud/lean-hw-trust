import Lean
import Graphiti.Core.AssocList
import Graphiti.Core.AssocList.Basic
import Graphiti.Core.AssocList.Bijective
import Graphiti.Core.AssocList.Lemmas
import Graphiti.Core.Basic
import Graphiti.Core.BasicLemmas
import Graphiti.Core.Dataflow
import Graphiti.Core.Dataflow.BluespecPrinter
import Graphiti.Core.Dataflow.Component
import Graphiti.Core.Dataflow.DotParser
import Graphiti.Core.Dataflow.DynamaticPrinter
import Graphiti.Core.Dataflow.DynamaticTypes
import Graphiti.Core.Dataflow.InferTypes
import Graphiti.Core.Dataflow.JSLang
import Graphiti.Core.Dataflow.JsonParser
import Graphiti.Core.Dataflow.Rewrites
import Graphiti.Core.Dataflow.Rewrites.BranchMuxToPure
import Graphiti.Core.Dataflow.Rewrites.BranchPureMuxLeft
import Graphiti.Core.Dataflow.Rewrites.BranchPureMuxRight
import Graphiti.Core.Dataflow.Rewrites.CombineBranch
import Graphiti.Core.Dataflow.Rewrites.CombineMux
import Graphiti.Core.Dataflow.Rewrites.Fork10Rewrite
import Graphiti.Core.Dataflow.Rewrites.Fork3Rewrite
import Graphiti.Core.Dataflow.Rewrites.Fork4Rewrite
import Graphiti.Core.Dataflow.Rewrites.Fork5Rewrite
import Graphiti.Core.Dataflow.Rewrites.Fork6Rewrite
import Graphiti.Core.Dataflow.Rewrites.Fork7Rewrite
import Graphiti.Core.Dataflow.Rewrites.Fork8Rewrite
import Graphiti.Core.Dataflow.Rewrites.Fork9Rewrite
import Graphiti.Core.Dataflow.Rewrites.ForkJoin
import Graphiti.Core.Dataflow.Rewrites.ForkPure
import Graphiti.Core.Dataflow.Rewrites.JoinAssocL
import Graphiti.Core.Dataflow.Rewrites.JoinAssocR
import Graphiti.Core.Dataflow.Rewrites.JoinComm
import Graphiti.Core.Dataflow.Rewrites.JoinCommCorrect
import Graphiti.Core.Dataflow.Rewrites.JoinQueueLeftRewrite
import Graphiti.Core.Dataflow.Rewrites.JoinQueueRightRewrite
import Graphiti.Core.Dataflow.Rewrites.JoinRewrite
import Graphiti.Core.Dataflow.Rewrites.JoinSplitElim
import Graphiti.Core.Dataflow.Rewrites.JoinSplitLoopCond
import Graphiti.Core.Dataflow.Rewrites.JoinSplitLoopCondAlt
import Graphiti.Core.Dataflow.Rewrites.LoadRewrite
import Graphiti.Core.Dataflow.Rewrites.LoopImplementationProof
import Graphiti.Core.Dataflow.Rewrites.LoopRewrite2
import Graphiti.Core.Dataflow.Rewrites.LoopRewriteCorrect
import Graphiti.Core.Dataflow.Rewrites.MuxQueueRightRewrite
import Graphiti.Core.Dataflow.Rewrites.PureJoinLeft
import Graphiti.Core.Dataflow.Rewrites.PureJoinRight
import Graphiti.Core.Dataflow.Rewrites.PureRewrites
import Graphiti.Core.Dataflow.Rewrites.PureSeqComp
import Graphiti.Core.Dataflow.Rewrites.PureSink
import Graphiti.Core.Dataflow.Rewrites.PureSplitLeft
import Graphiti.Core.Dataflow.Rewrites.PureSplitRight
import Graphiti.Core.Dataflow.Rewrites.ReduceSplitJoin
import Graphiti.Core.Dataflow.Rewrites.SplitSinkLeft
import Graphiti.Core.Dataflow.Rewrites.SplitSinkRight
import Graphiti.Core.Dataflow.TypeExpr
import Graphiti.Core.Graph
import Graphiti.Core.Graph.Environment
import Graphiti.Core.Graph.ExprHigh
import Graphiti.Core.Graph.ExprHighElaborator
import Graphiti.Core.Graph.ExprHighLemmas
import Graphiti.Core.Graph.ExprLow
import Graphiti.Core.Graph.ExprLowLemmas
import Graphiti.Core.Graph.Module
import Graphiti.Core.Graph.ModuleLemmas
import Graphiti.Core.Graph.ModuleReduction
import Graphiti.Core.Graph.WellTyped
import Graphiti.Core.Netlist
import Graphiti.Core.Netlist.VerilogExport
import Graphiti.Core.Rewriter
import Graphiti.Core.RewriterLemmas
import Graphiti.Core.Simp
import Graphiti.Core.StateTrace
import Graphiti.Core.StateTransition
import Graphiti.Core.Tactic
import Graphiti.Core.Types
import Graphiti.Projects.AnalogCircuit
import Graphiti.Projects.CFG.Basic
import Graphiti.Projects.CFG.CFGNodeToDFGNode
import Graphiti.Projects.CFG.MoveRW
import Graphiti.Projects.CFG.Test
import Graphiti.Projects.CombinationalStream
import Graphiti.Projects.DeadlockRefinement
import Graphiti.Projects.Flushability
import Graphiti.Projects.Flushability.ConfluentModule
import Graphiti.Projects.Flushability.DeterministicModule
import Graphiti.Projects.Flushability.FlushedModule
import Graphiti.Projects.Flushability.JoinRewriteCorrect
import Graphiti.Projects.Flushability.ModuleRefinement
import Graphiti.Projects.Flushability.ModuleWellformeness
import Graphiti.Projects.Flushability.Outputability
import Graphiti.Projects.Flushability.RuleSwapping
import Graphiti.Projects.Flushability.SimulationRelation
import Graphiti.Projects.Liveness.ComposedModule
import Graphiti.Projects.Liveness.StateTransitionLiveness
import Graphiti.Projects.Noc.Buffer
import Graphiti.Projects.Noc.BuildExpr
import Graphiti.Projects.Noc.BuildModule
import Graphiti.Projects.Noc.CorrectNoc
import Graphiti.Projects.Noc.CorrectNocProof
import Graphiti.Projects.Noc.Examples.TorusBag
import Graphiti.Projects.Noc.Lang
import Graphiti.Projects.Noc.Lemmas
import Graphiti.Projects.Noc.Spec
import Graphiti.Projects.Noc.Tactic
import Graphiti.Projects.Noc.Topology.Mesh2D
import Graphiti.Projects.Noc.Topology.Torus
import Graphiti.Projects.Noc.Utils
import Graphiti.Projects.TaggerRewrites.FusionParallelTaggers
import Graphiti.Projects.TaggerRewrites.FusionTaggerTagger
import Graphiti.Projects.TaggerRewrites.PushTaggerOutsideBranch
import GraphitiTest.Core.Dataflow.AppliedLoopRewrite
import GraphitiTest.Core.Dataflow.InferTypes
import GraphitiTest.Core.Dataflow.TypeExpr
import GraphitiTest.Core.Rewriter
import GraphitiTest.Core.RewriterLemmas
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

def auditMods : Array (Name × String) := #[(`Graphiti.Core.AssocList, "documented"), (`Graphiti.Core.AssocList.Basic, "documented"), (`Graphiti.Core.AssocList.Bijective, "documented"), (`Graphiti.Core.AssocList.Lemmas, "documented"), (`Graphiti.Core.Basic, "documented"), (`Graphiti.Core.BasicLemmas, "documented"), (`Graphiti.Core.Dataflow, "documented"), (`Graphiti.Core.Dataflow.BluespecPrinter, "documented"), (`Graphiti.Core.Dataflow.Component, "documented"), (`Graphiti.Core.Dataflow.DotParser, "documented"), (`Graphiti.Core.Dataflow.DynamaticPrinter, "documented"), (`Graphiti.Core.Dataflow.DynamaticTypes, "documented"), (`Graphiti.Core.Dataflow.InferTypes, "documented"), (`Graphiti.Core.Dataflow.JSLang, "documented"), (`Graphiti.Core.Dataflow.JsonParser, "documented"), (`Graphiti.Core.Dataflow.Rewrites, "documented"), (`Graphiti.Core.Dataflow.Rewrites.BranchMuxToPure, "documented"), (`Graphiti.Core.Dataflow.Rewrites.BranchPureMuxLeft, "documented"), (`Graphiti.Core.Dataflow.Rewrites.BranchPureMuxRight, "documented"), (`Graphiti.Core.Dataflow.Rewrites.CombineBranch, "documented"), (`Graphiti.Core.Dataflow.Rewrites.CombineMux, "documented"), (`Graphiti.Core.Dataflow.Rewrites.Fork10Rewrite, "documented"), (`Graphiti.Core.Dataflow.Rewrites.Fork3Rewrite, "documented"), (`Graphiti.Core.Dataflow.Rewrites.Fork4Rewrite, "documented"), (`Graphiti.Core.Dataflow.Rewrites.Fork5Rewrite, "documented"), (`Graphiti.Core.Dataflow.Rewrites.Fork6Rewrite, "documented"), (`Graphiti.Core.Dataflow.Rewrites.Fork7Rewrite, "documented"), (`Graphiti.Core.Dataflow.Rewrites.Fork8Rewrite, "documented"), (`Graphiti.Core.Dataflow.Rewrites.Fork9Rewrite, "documented"), (`Graphiti.Core.Dataflow.Rewrites.ForkJoin, "documented"), (`Graphiti.Core.Dataflow.Rewrites.ForkPure, "documented"), (`Graphiti.Core.Dataflow.Rewrites.JoinAssocL, "documented"), (`Graphiti.Core.Dataflow.Rewrites.JoinAssocR, "documented"), (`Graphiti.Core.Dataflow.Rewrites.JoinComm, "documented"), (`Graphiti.Core.Dataflow.Rewrites.JoinCommCorrect, "documented"), (`Graphiti.Core.Dataflow.Rewrites.JoinQueueLeftRewrite, "documented"), (`Graphiti.Core.Dataflow.Rewrites.JoinQueueRightRewrite, "documented"), (`Graphiti.Core.Dataflow.Rewrites.JoinRewrite, "documented"), (`Graphiti.Core.Dataflow.Rewrites.JoinSplitElim, "documented"), (`Graphiti.Core.Dataflow.Rewrites.JoinSplitLoopCond, "documented"), (`Graphiti.Core.Dataflow.Rewrites.JoinSplitLoopCondAlt, "documented"), (`Graphiti.Core.Dataflow.Rewrites.LoadRewrite, "documented"), (`Graphiti.Core.Dataflow.Rewrites.LoopImplementationProof, "documented"), (`Graphiti.Core.Dataflow.Rewrites.LoopRewrite2, "documented"), (`Graphiti.Core.Dataflow.Rewrites.LoopRewriteCorrect, "documented"), (`Graphiti.Core.Dataflow.Rewrites.MuxQueueRightRewrite, "documented"), (`Graphiti.Core.Dataflow.Rewrites.PureJoinLeft, "documented"), (`Graphiti.Core.Dataflow.Rewrites.PureJoinRight, "documented"), (`Graphiti.Core.Dataflow.Rewrites.PureRewrites, "documented"), (`Graphiti.Core.Dataflow.Rewrites.PureSeqComp, "documented"), (`Graphiti.Core.Dataflow.Rewrites.PureSink, "documented"), (`Graphiti.Core.Dataflow.Rewrites.PureSplitLeft, "documented"), (`Graphiti.Core.Dataflow.Rewrites.PureSplitRight, "documented"), (`Graphiti.Core.Dataflow.Rewrites.ReduceSplitJoin, "documented"), (`Graphiti.Core.Dataflow.Rewrites.SplitSinkLeft, "documented"), (`Graphiti.Core.Dataflow.Rewrites.SplitSinkRight, "documented"), (`Graphiti.Core.Dataflow.TypeExpr, "documented"), (`Graphiti.Core.Graph, "documented"), (`Graphiti.Core.Graph.Environment, "documented"), (`Graphiti.Core.Graph.ExprHigh, "documented"), (`Graphiti.Core.Graph.ExprHighElaborator, "documented"), (`Graphiti.Core.Graph.ExprHighLemmas, "documented"), (`Graphiti.Core.Graph.ExprLow, "documented"), (`Graphiti.Core.Graph.ExprLowLemmas, "documented"), (`Graphiti.Core.Graph.Module, "documented"), (`Graphiti.Core.Graph.ModuleLemmas, "documented"), (`Graphiti.Core.Graph.ModuleReduction, "documented"), (`Graphiti.Core.Graph.WellTyped, "documented"), (`Graphiti.Core.Netlist, "documented"), (`Graphiti.Core.Netlist.VerilogExport, "documented"), (`Graphiti.Core.Rewriter, "documented"), (`Graphiti.Core.RewriterLemmas, "documented"), (`Graphiti.Core.Simp, "documented"), (`Graphiti.Core.StateTrace, "documented"), (`Graphiti.Core.StateTransition, "documented"), (`Graphiti.Core.Tactic, "documented"), (`Graphiti.Core.Types, "documented"), (`Graphiti.Projects.AnalogCircuit, "documented"), (`Graphiti.Projects.CFG.Basic, "documented"), (`Graphiti.Projects.CFG.CFGNodeToDFGNode, "documented"), (`Graphiti.Projects.CFG.MoveRW, "documented"), (`Graphiti.Projects.CFG.Test, "documented"), (`Graphiti.Projects.CombinationalStream, "documented"), (`Graphiti.Projects.DeadlockRefinement, "documented"), (`Graphiti.Projects.Flushability, "documented"), (`Graphiti.Projects.Flushability.ConfluentModule, "documented"), (`Graphiti.Projects.Flushability.DeterministicModule, "documented"), (`Graphiti.Projects.Flushability.FlushedModule, "documented"), (`Graphiti.Projects.Flushability.JoinRewriteCorrect, "documented"), (`Graphiti.Projects.Flushability.ModuleRefinement, "documented"), (`Graphiti.Projects.Flushability.ModuleWellformeness, "documented"), (`Graphiti.Projects.Flushability.Outputability, "documented"), (`Graphiti.Projects.Flushability.RuleSwapping, "documented"), (`Graphiti.Projects.Flushability.SimulationRelation, "documented"), (`Graphiti.Projects.Liveness.ComposedModule, "documented"), (`Graphiti.Projects.Liveness.StateTransitionLiveness, "documented"), (`Graphiti.Projects.Noc.Buffer, "documented"), (`Graphiti.Projects.Noc.BuildExpr, "documented"), (`Graphiti.Projects.Noc.BuildModule, "documented"), (`Graphiti.Projects.Noc.CorrectNoc, "documented"), (`Graphiti.Projects.Noc.CorrectNocProof, "documented"), (`Graphiti.Projects.Noc.Examples.TorusBag, "documented"), (`Graphiti.Projects.Noc.Lang, "documented"), (`Graphiti.Projects.Noc.Lemmas, "documented"), (`Graphiti.Projects.Noc.Spec, "documented"), (`Graphiti.Projects.Noc.Tactic, "documented"), (`Graphiti.Projects.Noc.Topology.Mesh2D, "documented"), (`Graphiti.Projects.Noc.Topology.Torus, "documented"), (`Graphiti.Projects.Noc.Utils, "documented"), (`Graphiti.Projects.TaggerRewrites.FusionParallelTaggers, "documented"), (`Graphiti.Projects.TaggerRewrites.FusionTaggerTagger, "documented"), (`Graphiti.Projects.TaggerRewrites.PushTaggerOutsideBranch, "documented"), (`GraphitiTest.Core.Dataflow.AppliedLoopRewrite, "documented"), (`GraphitiTest.Core.Dataflow.InferTypes, "documented"), (`GraphitiTest.Core.Dataflow.TypeExpr, "documented"), (`GraphitiTest.Core.Rewriter, "documented"), (`GraphitiTest.Core.RewriterLemmas, "documented")]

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
  IO.FS.writeFile "$ROOT/tools/lean-hw-audit/test/results_all/graphiti/closure-batch-0.tsv" out
  IO.println s!"AUDITED {n} theorems; crosschecked {checked} vs collectAxioms; mismatches {mismatch}"
