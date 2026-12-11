import Ruby.Sorter.Correctness
open Ruby Ruby.Sorter
#check @bitonicSorter_sorts
#check @bitonicSorter_pipelined
#print values
-- (a) the only hypothesis 0 < k is met by k = 1 (4-bit words); n = 2 gives four inputs.
-- input word i has value (3 - i): an unsorted input vector.
def input : Fin (2^2) → Fin (1*4) → Bool := fun i j => ((3 - i.val) >>> j.val) % 2 == 1
#check (bitonicSorter_sorts (by decide : 0 < 1) 2 input)
-- (b) the conclusion is not an identity: the decoded input is not already sorted,
-- so the hardware output must permute the words.
example : values input = [3, 2, 1, 0] := by decide
example : ¬ List.Pairwise (· ≤ ·) (values input) := by
  rw [show values input = [3, 2, 1, 0] by decide]; decide
-- (mergeSort's output is sorted, so the hardware output differs from its input here.)
-- (c) the spec is List.mergeSort on decoded words, independent of the Circuit term.
example (k : Nat) (hk : 0 < k) (n : Nat) (x : Fin (2^n) → Fin (k*4) → Bool) :
    values ((bitonicSorter k n).eval x) = (values x).mergeSort (· ≤ ·) := by
  fail_if_success trivial
  fail_if_success rfl
  fail_if_success (solve | simp)
  exact bitonicSorter_sorts hk n x
