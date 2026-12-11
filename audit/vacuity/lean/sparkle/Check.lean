import Sparkle.Verification.CounterProps
import SparkleProof.Single
open counter8_en.Verify Sparkle.Verification.CounterProps
open Sparkle.Core.Domain Sparkle.Core.Signal

/-! ## 1. Verified synthesis (README headline): `#ved_u1 delay8` -/
def delay8 (x : Signal defaultDomain (BitVec 8)) : Signal defaultDomain (BitVec 8) :=
  Signal.register 0#8 x
#ved_u1 delay8
#check delay8.ved_u1
#print axioms delay8.ved_u1
open Tools.VedU1Contract in
#print OutputsStmt
-- (a) OutputsStmt quantifies over well-ordered arrangements of the body; the OrderStmt
-- conjunct of the same theorem supplies one, so OutputsStmt is not vacuously true.
open Tools.VedU1Contract in
example : ∃ b, OrderOk delay8.ved_mod b = true := delay8.ved_u1.2.2.2.1
open Tools.VedU1Contract in
example : ∃ b, OutputsOn delay8.ved_contract delay8.ved_mod b delay8 := by
  obtain ⟨b, hb⟩ := delay8.ved_u1.2.2.2.1
  have hperm := hb
  simp only [OrderOk, Bool.and_eq_true, decide_eq_true_eq] at hperm
  obtain ⟨⟨⟨⟨⟨⟨⟨⟨hp, hwo⟩, _⟩, _⟩, _⟩, _⟩, _⟩, _⟩, _⟩ := hperm
  exact ⟨b, delay8.ved_u1.2.2.2.2 b (Sparkle.IR.Reorder.isPermOf_sound hp)
    (Sparkle.IR.Reorder.woCheck_sound _ _ hwo)⟩

/-! ## 2. Counter properties (CounterProps) -/
#check @counter_counts_correctly
#check @auto_assert_0
#print axioms auto_assert_0
-- (a) a real trace inside the bound.
example : (7 : Nat) < 256 := by decide
example : ({rst := 1, en := 0} : Input).rst = 1 := rfl
-- (b) the multi-cycle statement is not closed by generic tactics.
example (n : Nat) (h : n < 256) :
    (nSteps {count_reg := 0#8} {rst := 0, en := 1} n).count_reg = BitVec.ofNat 8 n := by
  fail_if_success trivial
  fail_if_success rfl
  fail_if_success (solve | simp)
  exact counter_counts_correctly n h
-- the single-cycle facts are one simp step from the generated nextState (trivial by design):
example (s : State) : (nextState s {rst := 0, en := 1}).count_reg = s.count_reg + 1 := by
  simp [nextState]
-- The macro-generated assertion (closed by `sorry` in the project) is true: kernel proof here.
example (s : State) (i : Input) :
    let ns := nextState s i
    ((if (i.rst != 0) = true then if (ns.count_reg == 0#8) = true then 1 else 0 else 1#1) != 0) = true := by
  intro ns
  by_cases h : i.rst = 0
  · simp [h]
  · have h1 : i.rst = 1#1 := by bv_omega
    have : ns.count_reg = 0#8 := by simp [ns, nextState, h1]
    simp [h1, this]
