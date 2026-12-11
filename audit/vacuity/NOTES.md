# B4 vacuity and triviality spot checks: notes

All Lean checks ran with `run_checks.py` inside `bwrap --ro-bind / /`. Only `audit/vacuity/` was
writable, so neither Lean nor Lake could write into `artifacts/`. There were at most 2 Lean
processes at a time, each with a 540 s timeout. `lake env lean` was used where the project is a
Lake package. It built nothing; lean-mlir only warned "manifest out of date". The exceptions:
systolic-abft-checker and LeanHardware case_cpu use plain `lean`. For LeanHardware, `LEAN_PATH` is
set as in `case_cpu/scripts/bridge.py`. Each project's file is `lean/<project>/Check.lean` and its
output is `Check.log`. Every log exits 0. `sorryAx` in the logs appears only in `#print axioms`
output, for theorems the trust audit already flags.

Checks: (a) the hypotheses can all be met at once; (b) the conclusion is not trivial (where it
applies, `fail_if_success trivial/rfl/simp` before the real proof); (c) the spec is independent of
the implementation.

## HDLean
- `Counter.Challenge.correctness` and `Fifo.Challenge.correctness` are `RefinesAfterReset` statements
  (HDLean/Semantics/Machine.lean:67). The premises are reset during the first r cycles and no
  reset afterwards.
- (a) A concrete counter trace and the library's `resetSchedule` meet both premises. Both theorems
  were instantiated on these traces, with w = 8 for the FIFO.
- (c) The references are mathematical models: a mod-10 counter and a bounded List queue
  (`Designs/*/Spec.lean`). The implementation is the RTL `Design.denote`. The generic tactics fail
  on the goal.

## lambda-hdl
- `runDesign_opt_eq` has no hypotheses. `HDesign.opt` really rewrites expressions (Lean examples
  with mux and and), so the theorem relates two different designs.
- `stepModule_dce_eq` assumes `TopSorted m.wires`. A nonempty wire list satisfies it (Lean example).
- Per the README, the emitters are unproved. This check covers only the Lean semantics.

## ruby-lean
- `bitonicSorter_sorts` and `bitonicSorter_pipelined` have the single hypothesis 0 < k, met by
  k = 1. The input used decodes to [3,2,1,0], which is not sorted, so the theorem forces the
  circuit to permute it.
- The spec is `List.mergeSort` of decoded words, independent of the `Circuit` term.

## wavelet
- `sim_compile_fn`: a one-parameter identity `Fn` with concrete instances satisfies `AffineVar`.
  The theorem was instantiated on it, and simp/trivial do not close it.
- Both `sim_compile_fn` and `compile_forward_sim` are forward simulations (Lts.SimilaritySt,
  Semantics/Lts.lean:393). The other direction relies on `compile_strong_norm`
  (Thm/HighLevel.lean:134), whose confluence and determinacy hypotheses were not witnessed here.

## graphiti
- `JoinComm.refines` and `verified_rewrite` take the typeclass hypothesis
  `[Environment Env.well_formed lhsLower]`. A concrete instance was built (one `join` on Nat × Bool
  at type 0) and both were instantiated. The rhs module has an initial state, so `refines_initial`
  is not vacuous, and φ (line 124) relates queue contents.
- `LoopRewrite.refines` (the out-of-order loop rewrite): its Environment instance was not built.
  The proved rhs is `rhsGhostLower`, which uses `tagger_untagger_val_ghost`
  (LoopRewriteCorrect.lean:232-235), and not the executable `LoopRewrite.rewrite` with the real
  tagger (LoopRewrite.lean:203-207). No theorem linking the ghost tagger to the real one was found
  in Graphiti/. This is a fidelity gap, not vacuity.
- `run'_refines` is generic. A `VerifiedRewrite` instance exists for the witnessed environment.

## lean-mlir
- `denote_rewritePeepholeAt` has no hypotheses. Its strength comes from the `correct` field of
  `PeepholeRewrite`.
- The paper examples are poison refinements, where poison ⊑ anything. They would be trivial if
  their left-hand side were always poison. At w = 8 the left-hand side is a value (12 and 8, by
  `decide`), and ⊑ rejects distinct values and a wrong right-hand side.

## LNSym
- `sha512_block_armv8_loop_1` (kernel-only): the hypotheses (`SHA512.prelude`) constrain separate
  parts of `ArmState`: the program map, PC, error flag, distinct GPR/SFP registers and two memory
  regions. Only the four-region separation is relational, and it is met by concrete addresses
  (Lean). No full ArmState witness was built, because its fields are private.
- The conclusion is a narrow postcondition: N = 1, 8 instructions of the loop. It is not SHA-512
  functional correctness.
- `gcm_gmult_v8_program_run_27`: the hypotheses are met in the same way, and the conclusion is
  against the independent `GCMGmultV8_alt`. Its proof reaches `sorryAx` (already reported).

## sparkle
- README headline: `#ved_u1 delay8` was re-run and gives a kernel-only theorem.
  `U1Stmt = Corr ∧ Shape ∧ Width ∧ OrderStmt ∧ OutputsStmt`. `OutputsStmt` quantifies over
  well-ordered arrangements, and the `OrderStmt` conjunct provides one. The derivation of
  `OutputsOn` for that arrangement was proved in Lean, so the statement is not vacuous. The spec is
  the user's Lean function and the implementation is the synthesised IR.
- `counter_counts_correctly` needs induction (generic tactics fail). Its single-cycle siblings are
  one `simp [nextState]` step.
- The macro-generated `auto_assert_0` is closed by `sorry` in the project (Macro.lean:92), but its
  statement is true: it was proved in the check without sorry.

## systolic-abft-checker
- The project already has concrete sanity examples. The check also meets every hypothesis of
  `single_error_located` at once and applies the theorem.
- The spec (`IsCorrect`, the exact product mod m) is independent of the checksum formulas. The
  model is linked to the RTL by reading only (the file says so).

## LeanHardware (case_cpu)
- `rtl_isa_refinement`: the only hypothesis is reset = true. However, `CaseCPU.reference`
  (case_cpu/lean/Refinement.lean:101-106) applies ISA steps to the instructions that the
  implementation's own `cycle` retires. A pipeline that retires nothing, or drops instructions,
  would satisfy it too. This is a safety refinement, and the docstring states it makes no liveness
  claim. Spec independence is therefore partial.
- `drained_refinement` (Refinement.lean:208) closes this gap at the cycle-spec level. A
  non-degenerate witness was checked by `decide`: one addi, 8 idle cycles, drained, one accepted
  instruction. It is not composed with the RTL bridge into a single theorem.
- The RTL theorems depend on native_decide/bv_decide axioms (printed; README-declared).

## kaufmann_saccomani (PacSat)
- `is_multiplier` (examples/sp_ar_cl_4.lean) has no hypotheses. Risk: `fromFile` falls back to
  `default` on a parse failure (PacSat/Aiger.lean:184-187), which could make both sides 0.
- Ruled out by `decide`: the parsed circuit has 4 + 4 inputs and 8 outputs (Check.lean).
  A = 3, B = 5 gives output 15 by `decide +kernel` (CheckEval.lean, a trimmed copy without the
  native_decide proof; about 5 min).
- The operand layout (`aBits`, `bBits`) is supplied by hand, because AIGER does not record it.
- The final step uses native_decide (already reported).

## sail-riscv-lean
- Skipped per the task: it is a model, not a proof development.
