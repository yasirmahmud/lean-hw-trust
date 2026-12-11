import Designs.Counter.Challenge
import Designs.Fifo.Challenge
open HDLean
#check @Counter.Challenge.correctness
#check @Fifo.Challenge.correctness
#print RefinesAfterReset
-- (a) the reset preconditions of RefinesAfterReset (r = 1) hold together for a concrete
-- input trace with real payload words; the library's resetSchedule_valid gives this for all traces.
def counterIns (t : Nat) : Array Nat × Bool := (#[t % 2], decide (t < 1))
example : (∀ t, t < 1 → (counterIns t).2 = true) ∧ (∀ t, 1 ≤ t → (counterIns t).2 = false) := by
  constructor <;> intro t ht <;> simp [counterIns] <;> omega
-- so the theorem applies to it (the conclusion is a genuine statement about this trace):
example (s0 : _) (t : Nat) := Counter.Challenge.correctness s0 counterIns
  (by intro t ht; simp [counterIns]; omega) (by intro t ht; simp [counterIns]; omega) t
-- FIFO: width 8 meets hw, and resetSchedule satisfies both reset hypotheses.
example (s0 : Rtl.Store) := Fifo.Challenge.correctness 8 (by decide) s0 (resetSchedule 1 (fun _ => #[1, 0, 42]))
  (resetSchedule_valid 1 _).1 (resetSchedule_valid 1 _).2 5
-- (c) the references are independent mathematical models (mod-10 counter; bounded list queue).
#print Counter.spec
#print Fifo.spec
example : Counter.spec.next 9 true = 0 := rfl
example : Counter.spec.next 3 true = 4 := rfl
example : Counter.spec.next 3 false = 3 := rfl
example : (Fifo.spec Nat 2).out [] ≠ (Fifo.spec Nat 2).out [7] := by decide
example : (Fifo.spec Nat 2).next [1, 2] ⟨true, 3, false⟩ = [1, 2] := rfl
-- (b) not closed by generic tactics.
example : RefinesAfterReset (Counter.Word.design.denote Counter.Word.moore)
    Counter.Word.wordSpec Counter.Word.value 1 := by
  fail_if_success trivial
  fail_if_success rfl
  fail_if_success (solve | simp)
  exact Counter.Challenge.correctness
