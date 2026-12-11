# Lean hardware trust audit

762 theorems in 66 built modules; 463.3s; exit 1.
Counts: 641 kernel, 34 bv_decide, 1 native_decide, 18 custom_axiom, 0 kernel_skipped, 68 sorry.
Cross-checks: 60; mismatches: 0. Generated lemmas excluded: 714.

Non-kernel findings (all affected modules; theorem details in theorems.tsv):

- **bv_decide**: Blase.Fast.BitStream (8); Blase.SingleWidth.Tests (19); BlaseTest.QualitativeExamples (5); BlaseTest.Rover (2)
- **native_decide**: SSA.Projects.PaperExamples.PaperExamples (1)
- **custom_axiom**: Blase.SingleWidth.Tests (1); Blase.WidthGeneralize.Tactic (1); BlaseTest.Rover (16)
- **sorry**: Blase.SingleWidth.Tests (3); Blase.WidthGeneralize.Tactic (4); BlaseTest.QualitativeExamples (4); BlaseTest.Rover (22); SSA.Projects.InstCombine.HackersDelight.ch2_1DeMorgan (9); SSA.Projects.InstCombine.HackersDelight.ch2_2AdditionAndLogicalOps (22); SSA.Projects.LeanMlirCommon.SimplyTyped.Substitution (1); SSA.Projects.Tensor1D.Tensor1D (3)
- Axiom `Test.Rover.AxBoundedModelCheck`: BlaseTest.Rover.
- Axiom `WidthGeneralize.Tactic.specializeAxiom`: Blase.WidthGeneralize.Tactic.
- Axiom `hashMap_missing`: Blase.SingleWidth.Tests.
- Native code check: 2 auxiliary/use records unresolved; reached []; modules: Blase.SingleWidth.Tests, SSA.Projects.PaperExamples.PaperExamples.

Source scan (all own sources, including unbuilt): axiom_decl=11, bv_decide=135, debug_skipKernelTC=9076, implemented_by=5, maxHeartbeats_0=2, native_decide=7, ofReduceBool=4, sorry=20057, unsafe_decl=15.
Scope: built declarations only; generated-name and source-option heuristics apply. Semantic vacuity and unverified front ends are outside this audit. Full evidence: summary.json and batch logs.
