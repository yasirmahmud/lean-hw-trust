import Graphiti.Core.Dataflow.Rewrites.JoinCommCorrect
import Graphiti.Core.Dataflow.Rewrites.LoopImplementationProof
open Graphiti Batteries
#check @Graphiti.JoinComm.refines
#check @Graphiti.JoinComm.verified_rewrite
#check @Graphiti.LoopRewrite.refines
#check @Graphiti.run'_refines
#print Graphiti.Module.refines
#print Graphiti.JoinComm.φ

namespace VacuityCheck
open StringModule

/-- A concrete environment: one `join` node on `Nat × Bool`, at type index 0. -/
noncomputable def ε0 : FinEnv String (String × Nat) :=
  [ (("join", 0), ⟨_, StringModule.join Nat Bool⟩) ].toAssocList

theorem ε0_find : ε0.find? ("join", 0) = some ⟨_, StringModule.join Nat Bool⟩ := by
  simp [ε0]

theorem ε0_wf : ε0.toEnv.well_formed := by
  rw [Env.well_formed_alt_correct]
  simp [Env.well_formed_alt, Env.well_formed'', ε0]
  grind

theorem ε0_max : ε0.max_typeD ≤ 0 := by
  simp [ε0, FinEnv.max_typeD, FinEnv.max_type, AssocList.keysList]

theorem lhs_wf0 : (JoinComm.lhsLower #v[0]).well_formed ε0.toEnv := by
  dsimp [drunfold_defs, reduceAssocListfind?, reduceExprHighLower, reduceExprHighLowerProdTR,
    reduceExprHighLowerConnTR, ExprHigh.uncurry, ExprLow.well_formed]
  simp [FinEnv.toEnv]
  simp [drcomponents, AssocList.keysList]
  decide

theorem lhs_wt0 : (JoinComm.lhsLower #v[0]).well_typed ε0.toEnv := by
  dsimp [drunfold_defs, reduceAssocListfind?, reduceExprHighLower, reduceExprHighLowerProdTR,
    reduceExprHighLowerConnTR, ExprHigh.uncurry, ExprLow.well_typed, ExprLow.build_module_interface]

/-- (a) The typeclass hypothesis of the JoinComm proof is satisfiable. -/
noncomputable instance env0 : Environment Env.well_formed JoinComm.lhsLower where
  ε := ε0
  max_type := 0
  types := #v[0]
  h_wf := ⟨ε0_wf, ε0_max⟩
  h_lhs_wt := lhs_wt0
  h_lhs_wf := lhs_wf0

/-- Hence the refinement and the verified rewrite are available for a concrete environment. -/
example := @JoinComm.refines env0
noncomputable example := @JoinComm.verified_rewrite env0

/-- (b) the implementation side has an initial state, so refines_initial is not vacuous. -/
example : ∃ p, (@JoinComm.rhsEvaled env0).init_state p := by
  simp [JoinComm.rhsEvaled]

end VacuityCheck
