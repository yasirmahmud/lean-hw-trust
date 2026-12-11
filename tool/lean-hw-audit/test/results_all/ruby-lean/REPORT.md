# Lean hardware trust audit

585 theorems in 31 built modules; 183.0s; exit 0.
Counts: 583 kernel, 2 bv_decide, 0 native_decide, 0 custom_axiom, 0 kernel_skipped, 0 sorry.
Cross-checks: 39; mismatches: 0. Generated lemmas excluded: 385.

Non-kernel findings (all affected modules; theorem details in theorems.tsv):

- **bv_decide**: BirdMeertens.CRC (2)

Source scan (all own sources, including unbuilt): bv_decide=1.
Scope: built declarations only; generated-name and source-option heuristics apply. Semantic vacuity and unverified front ends are outside this audit. Full evidence: summary.json and batch logs.
