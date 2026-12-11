import SSA.Projects.InstCombine.PaperExamples
import LeanMLIR.Transforms.Rewrite.Rewrite
open InstCombine
#check @denote_rewritePeepholeAt
#check @AlivePaperExamples.shift_mul
#check @AlivePaperExamples.bitvec_AddSub_1309
-- (a) no external hypotheses beyond the width w. (b) the poison-refinement relation
-- discriminates: poison is refined by anything, but distinct values are not related,
-- and a value is not refined by poison.
example : ¬ (LLVM.const? 8 3 ⊑ LLVM.const? 8 4) := by simp [LLVM.const?]
-- (b) the left-hand side of shift_mul is not always poison (which would make ⊑ trivial):
-- at w = 8, X = 3, Y = 2 it is the value 12, equal to the right-hand side.
example : LLVM.mul (LLVM.shl (LLVM.const? 8 1) (LLVM.const? 8 2)) (LLVM.const? 8 3)
    = LLVM.const? 8 12 := by decide
example : LLVM.shl (LLVM.const? 8 3) (LLVM.const? 8 2) = LLVM.const? 8 12 := by decide
-- AddSub_1309: (X & Y) + (X | Y) at X = 5, Y = 3 is the value 8 = X + Y.
example : LLVM.add (LLVM.and (LLVM.const? 8 5) (LLVM.const? 8 3)) (LLVM.or (LLVM.const? 8 5) (LLVM.const? 8 3))
    = LLVM.const? 8 8 := by decide
-- a wrong rewrite is rejected: (X & Y) + (X | Y) is not refined by X at X = 5, Y = 3.
example : ¬ (LLVM.add (LLVM.and (LLVM.const? 8 5) (LLVM.const? 8 3)) (LLVM.or (LLVM.const? 8 5) (LLVM.const? 8 3))
    ⊑ LLVM.const? 8 5) := by
  rw [show LLVM.add (LLVM.and (LLVM.const? 8 5) (LLVM.const? 8 3)) (LLVM.or (LLVM.const? 8 5) (LLVM.const? 8 3))
    = LLVM.const? 8 8 by decide]
  simp [LLVM.const?]
