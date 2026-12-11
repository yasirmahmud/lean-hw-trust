import LambdaHDL.Proofs.DesignOpt
import LambdaHDL.Core.DCE
open LambdaHDL
#check @DesignOpt.runDesign_opt_eq
#check @DesignOpt.traceDesign_opt_eq
#check @LambdaHDL.DCE.stepModule_dce_eq
-- (a) runDesign_opt_eq has no hypotheses; any design/input instantiates it.
def witnessDesign : HDesign := {top := "main", modules := []}
#check (DesignOpt.runDesign_opt_eq witnessDesign [])
-- (b/c) the optimizer is not the identity: it rewrites a mux with a constant select,
-- so the theorem relates two syntactically different designs.
example : (HExpr.mux (.litBit true) (.litBit false) (.litBit true)).opt = HExpr.litBit false := rfl
example : (HExpr.mux (.litBit true) (.litBit false) (.litBit true)) ≠ HExpr.litBit false := by
  intro h; cases h
example : (HExpr.bAnd (.ref .bit "a") (.litBit false)).opt ≠ HExpr.bAnd (.ref .bit "a") (.litBit false) := by
  intro h; simp [HExpr.opt, HExpr.optBAnd] at h
-- (a) the DCE hypothesis TopSorted is satisfiable by a nonempty wire list.
example : LambdaHDL.DCE.TopSorted [{name := "w0", ty := .bit, expr := .litBit true}] := by
  simp [LambdaHDL.DCE.TopSorted, HExpr.freeRefs]
-- the named proof is needed: generic tactics do not close the statement.
example (d : HDesign) (inputs : List HEnv) : runDesign d.opt inputs = runDesign d inputs := by
  fail_if_success trivial
  fail_if_success rfl
  fail_if_success (solve | simp)
  exact DesignOpt.runDesign_opt_eq d inputs
