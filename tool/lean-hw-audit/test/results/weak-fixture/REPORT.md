# Lean hardware trust audit

4 theorems in 2 built modules; 36.3s; exit 1.
Counts: 0 bv_decide, 1 custom_axiom, 0 kernel, 1 kernel_skipped, 1 native_decide, 1 sorry.
Cross-checks: 1; mismatches: 0. Generated lemmas excluded: 0.

Non-kernel findings (all affected modules; theorem details in theorems.tsv):

- **native_decide**: NativeFixture (1)
- **custom_axiom**: WeakFixture (1)
- **kernel_skipped**: WeakFixture (1)
- **sorry**: WeakFixture (1)
- Axiom `fixtureAssumption`: WeakFixture.
- Native code check: 1 auxiliary/use records resolved; reached [evaluated]; modules: NativeFixture.

Source scan (all own sources, including unbuilt): axiom_decl=1, debug_skipKernelTC=1, implemented_by=1, native_decide=1, sorry=1.
Scope: built declarations only; generated-name and source-option heuristics apply. Semantic vacuity and unverified front ends are outside this audit. Full evidence: summary.json and batch logs.
