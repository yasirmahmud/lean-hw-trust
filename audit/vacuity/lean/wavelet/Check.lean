import Wavelet.Thm.Compile.Fn.Simulation
import Wavelet.Seq.AffineVar
import Wavelet.Thm.HighLevel
open Wavelet Wavelet.Seq Wavelet.Semantics
#check @Wavelet.Compile.sim_compile_fn
-- An inhabited operator signature and concrete Boolean values.
instance : Arity Unit where
  ι := fun _ => 1
  ω := fun _ => 1
instance : InterpConsts Bool where
  toBool := some
  fromBool := id
  unique_fromBool_toBool := by intro b; rfl
  unique_toBool_fromBool := by intro b v h; exact Option.some.inj h
  isClonable := fun _ => true
  bool_clonable := by intro b; rfl
  junkVal := false
def identityFn : Fn Unit Nat Bool 1 1 :=
  { params := #v[0], rets := #v[0], body := .ret #v[0] }
example : identityFn.AffineVar := by
  constructor
  · decide
  · apply Expr.AffineVar.wf_ret <;> decide
#check (Wavelet.Compile.sim_compile_fn identityFn)
#check @Wavelet.compile_forward_sim
#print Lts.SimilaritySt
-- (b) the simulation is not closed by generic tactics for a concrete function.
example : identityFn.semantics ≲ᵣ (Wavelet.Compile.compileFn identityFn).semantics := by
  fail_if_success trivial
  fail_if_success (solve | simp)
  exact Wavelet.Compile.sim_compile_fn identityFn (by
    constructor
    · decide
    · apply Expr.AffineVar.wf_ret <;> decide)
