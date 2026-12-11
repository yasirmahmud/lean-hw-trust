import Proofs.SHA512.SHA512Loop
import Proofs.«AES-GCM».GCMGmultV8Sym
#check @SHA512.sha512_block_armv8_loop_1
#check @GCMGmultV8Program.gcm_gmult_v8_program_run_27
#print axioms SHA512.sha512_block_armv8_loop_1
#print axioms GCMGmultV8Program.gcm_gmult_v8_program_run_27
#print SHA512.prelude
-- Partial witness for (a): the only relational hypothesis between independent state
-- components in SHA512.prelude (N = 1) is pairwise separation of four memory regions,
-- with the K-table address fixed at 0x1b4300. Concrete choices of SP, CtxBase and
-- InputBase meet it. (The remaining conjuncts each fix a distinct register, the
-- program map, the error flag or the contents of these disjoint regions.)
theorem sepOf (a : BitVec 64) (an : Nat) (b : BitVec 64) (bn : Nat)
    (h1 : a.toNat + an ≤ 2^64) (h2 : b.toNat + bn ≤ 2^64)
    (h : a.toNat + an ≤ b.toNat ∨ a.toNat ≥ b.toNat + bn) :
    Memory.Region.separate (a, an) (b, bn) := ⟨h1, h2, h⟩
example : Memory.Region.pairwiseSeparate
   [(0x10000#64 - 16#64, 16),
    (0x20000#64,     64),
    (0x30000#64,   ((1#64).toNat * 128)),
    (SHA512.KtblAddr, (SHA2.k_512.length * 8))] := by
  unfold Memory.Region.pairwiseSeparate
  simp only [List.pairwise_cons, List.forall_mem_cons, Memory.Region.separate]
  repeat' apply And.intro
  all_goals (try (intro x hx; cases hx))
  all_goals (try exact List.Pairwise.nil)
  all_goals (apply mem_separate'.mk <;> decide)
-- GCM gmult: likewise three 16-byte regions at GPR0, GPR1, GPR1+16.
example : Memory.Region.pairwiseSeparate
    [(0x40000#64, 16), (0x50000#64, 16), (0x50000#64 + 16#64, 16)] := by
  unfold Memory.Region.pairwiseSeparate
  simp only [List.pairwise_cons, List.forall_mem_cons, Memory.Region.separate]
  repeat' apply And.intro
  all_goals (try (intro x hx; cases hx))
  all_goals (try exact List.Pairwise.nil)
  all_goals (apply mem_separate'.mk <;> decide)
-- the H1_lo constraint is met by any H0 (choose H1_lo := H0_hi ^^^ H0_lo).
example : ∃ H0_hi H0_lo H1_lo : BitVec 64, H1_lo = H0_hi ^^^ H0_lo := ⟨1, 2, 3, by decide⟩
