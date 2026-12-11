# Lean hardware trust audit

2 theorems in 2 built modules; 58.9s; exit 1.
Counts: 0 kernel, 0 bv_decide, 0 native_decide, 2 custom_axiom, 0 kernel_skipped, 0 sorry.
Cross-checks: 2; mismatches: 0. Generated lemmas excluded: 0.

Non-kernel findings (all affected modules; theorem details in theorems.tsv):

- **custom_axiom**: ConflictA (1); ConflictB (1)
- Axiom `sharedFixtureAxiom`: ConflictA, ConflictB.

Source scan (all own sources, including unbuilt): axiom_decl=3, debug_skipKernelTC=1, implemented_by=1, native_decide=1, sorry=1.
Scope: built declarations only; generated-name and source-option heuristics apply. Semantic vacuity and unverified front ends are outside this audit. Full evidence: summary.json and batch logs.
