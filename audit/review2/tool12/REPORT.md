# Review 2, issue 2: released package on all twelve projects

| Project | Theorems | C0 | C1 | C2 | C3 | Agreement | Cross-checks / mismatches |
| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| HDLean | 880 | 0 | 0 | 0 | 880 | Exact | 92 / 0 |
| LNSym | 2907 | 14 | 0 | 197 | 2696 | Exact | 162 / 0 |
| LeanHardware | 4632 | 0 | 0 | 1293 | 3339 | Exact | 357 / 0 |
| graphiti | 1124 | 83 | 0 | 0 | 1041 | Exact | 92 / 0 |
| kaufmann_saccomani | 228 | 0 | 0 | 1 | 227 | 1 axiom-set difference; classes exact | 18 / 0 |
| lambda-hdl | 304 | 0 | 0 | 0 | 304 | Exact | 38 / 0 |
| lean-mlir | 762 | 86 | 1 | 34 | 641 | Data exact; 1 class difference | 60 / 0 |
| ruby-lean | 585 | 0 | 0 | 2 | 583 | Exact | 39 / 0 |
| sail-riscv-lean | 1 | 0 | 0 | 0 | 1 | Exact | 96 / 0 |
| sparkle | 2288 | 11 | 13 | 183 | 2081 | Data exact; 13 class differences | 137 / 0 |
| systolic-abft-checker | 19 | 0 | 0 | 0 | 19 | Exact | 2 / 0 |
| wavelet | 564 | 0 | 0 | 0 | 564 | Exact | 36 / 0 |
| **Total** | **14294** | **194** | **14** | **1710** | **12376** | See differences below | **1129 / 0** |

There are **zero theorem identity, module, documented/supplemental-kind or descriptive-category differences**, and every per-kind summary total and all six Table 3 columns agree. Raw scope TSV records agree on complete axiom/marker sets. Against the classified TSV, 14,293/14,294 complete axiom sets agree. The remaining record is the separately archived PacSat theorem `examples.sp_ar_cl_4:Amulet.is_multiplier`: the isolated compiled source reports `[Amulet.is_multiplier._native.native_decide.ax_1_1, Classical.choice, MARK.bv_decide, Quot.sound, propext]`; the recorded classified row has `[Classical.choice, Quot.sound, is_multiplier._native.native_decide.ax_1_1, propext]`. The raw PacSat scope TSV contains the library only, so there is no contradictory raw archived row. This is a recorded archived-example extraction difference, not a theorem or checking-class difference; the theorem remains native_decide/C2. The unchanged isolated source and its build provenance are recorded by the earlier replay audit. No baseline row was changed and no namespace/marker normalization hides this difference.

The default package has 14 C1 results where the recorded paper assigns C2: 13 Sparkle theorems reach compiler-generated `Sparkle.IP.RV32.Opcode.ctorIdx` and/or `Sparkle.IP.RV32.ALUOp.ctorIdx` replacements; one Lean-MLIR theorem, `ToyRegion.P2.rewriteDidSomething`, reaches `Com.rec'`. The paper treats the former as compiler/runtime helpers and reviews the latter's equality theorem `Com.recAux'_eq`. The package deliberately requires a supplied replacement-equality assertion rather than inferring that review. Its default C1 classifications are conservative, reproducible differences. `override-evidence.log` prints the built equality theorem and confirms that its only axioms are `propext` and `Quot.sound`. All 14 theorem identities and expected/actual classes are preserved in `comparison.json`. No override assertion was silently supplied. The recorded `theorems_classified.tsv` contains descriptive categories, not C-code columns; expected C-codes are derived using the same category mapping as `audit/trust/make_project_levels.py`, and compared theorem by theorem. The project-level recorded ranges are consistent with these derived counts; M/T/A boundaries remain human judgments.

The strict runner intentionally exits 1 because these documented differences remain; `comparison.json` retains `passed: false`. This is not an unqualified exact-agreement claim.

## Cross-check sampling

The Lean loop visits `auditMods` in batch order, then `env.constants.map₁.toList` in the pinned environment's map order for each module. It skips internal names, non-theorem constants, and declarations owned by another module. It increments `n` for each remaining theorem and samples when `n % 25 == 1`: ordinals 1, 26, 51, and so on. The counter resets for every successful import batch. Thus the nominal rate is 4%, with `ceil(N/25)` checks per nonempty batch. Sampling occurs **before** Python's generated-lemma regex filter; excluded generated lemmas can be sampled. It is neither random nor a sample of the retained theorem list. The comparison removes `MARK.*` analysis markers, then checks both inclusions against `Lean.collectAxioms`, i.e. axiom-set equality. Failed import attempts contribute no completed checks.

Every actual sampled theorem, module, batch ordinal, and generated-exclusion flag is listed in each scope's `crosscheck-samples.json`. These files reconstruct the precise sample from the successful batch TSV emission order. There are 1,129 completed checks and zero mismatches; this denominator includes generated theorems. Sparkle's project total folds root, IP and sidecar samples together.

## Real-data trust paths

Real corpus C0 evidence is enumerated in `c0-evidence.json`: LNSym 14 sorry dependents; Sparkle 11; Lean-MLIR 68; Graphiti 81. All are C0. All 16 dependents of `Test.Rover.AxBoundedModelCheck`, the `hashMap_missing` dependent, the `WidthGeneralize.Tactic.specializeAxiom` dependent, and both Graphiti `bijectivePortRenaming_inverse` dependents are C0. The first, second and Graphiti axioms assert propositions; `specializeAxiom` inhabits arbitrary Sort and is C0 for that stronger reason. The Sparkle macro-generated `counter8_en.Verify.auto_assert_0` contains `sorryAx` and is C0.

Sail's source scan reports 75 axiom declarations, but its only retained theorem has an empty axiom set and remains C3. This corpus does not demonstrate a theorem *using* those primitives; the offline uninterpreted-constant fixture separately verifies that an inhabited-type primitive does not lower the class. Categories distinguish all 421 bv_decide results from 1,303 native_decide results; the 53 mixed LeanHardware results retain the recorded native_decide precedence. The Lean-MLIR legacy pass resolves all 34 bv_decide cases and explicitly finds its project override.

`ci` on Sparkle's `Sparkle.Verification.CounterProps`, with neither `--replay` nor `--require-replay`, exits 1 and rejects exactly `counter8_en.Verify.auto_assert_0`; see `ci.log`, `ci.exit` and `ci-sparkle/summary.json`. There are **no kernel_skipped records in the recorded twelve-project corpus**. Kernel-bypass detection is therefore exercised by the scoped/transitive bypass and Good/Bad unit fixtures, not claimed as a positive real-data result. Their successful kernel rejection is part of the 19-test log.

## Fixes and reruns

The package's legacy native analysis previously returned unresolved for every `Lean.ofReduceBool` use without a named auxiliary axiom, giving all 35 Lean-MLIR native-backed theorems C1. It now follows the entire theorem proof closure, including replacement bodies, as a conservative superset of evaluated code. This establishes absence of project overrides for the 34 bv_decide results (now C2) and identifies `Com.rec'` in the remaining theorem. Named auxiliary axioms retain their original, narrower code-cone traversal. A missing lookup still fails closed. The affected native pass was rerun against the actual Lean-MLIR environment; `lean-mlir/native-final/` contains its final generated query and results.

The CLI now accepts an empty `--documented` list, allowing fully supplemental scopes such as Sparkle-IP to be audited without relabeling outputs. A new integration test verifies this behavior. The original 18 tests plus that regression test pass (19 total). The unittest scratch root can now be set through `LEAN_TRUST_AUDIT_TEST_TMPDIR`; final test outputs are under this report's directory.

The new portable `tests/regression_all.py` relocates the earlier replay inventory under INPUT_ROOT, uses explicit module selections, includes all raw batch TSVs, and compares against the classified TSV, per-kind summary CSV, and Table 3. Dependency search paths are separated from own-code inventories. Initial attempts that mistakenly put dependency roots in the project inventory exceeded Lean elaboration recursion depth; corrected attempts are used for the final comparison. Initial logs are retained under `initial-attempts/`. Graphiti needed four successful import batches; LeanHardware needed two. These splits are handled by the package without modifying any input module.

## Scope, reproducibility and limits

All 14 audit scopes were rerun, covering all 12 projects and 14,294 retained theorem records. Sparkle folds 2,126 root records, 57 IP records and 105 sidecar records. PacSat includes 227 library records plus its standalone example. LeanHardware includes Lake and direct-build outputs. The prior replay audit's read-only isolated builds supplied the PacSat example, systolic checker and compatible Sparkle sidecar outputs. No corpus scope is omitted; no new corpus rebuild was needed. No new kernel replay campaign is claimed here.

Commands used installed toolchains only, without Lake evaluation or network access. The regression launcher ran at niceness 10 with `--jobs 2`; no more than three Lean commands ran concurrently (below the eight-process limit). Fixture builds used isolated scratch copies. Artifacts, recorded trust data, earlier replay data and paper inputs were not modified. The compiler workaround was supplied through `--lean-cc` when available.

Reproduce from the corpus checkout root:

```sh
PYTHONDONTWRITEBYTECODE=1 nice -n 10 python3 -B release/lean-trust-audit/tests/regression_all.py INPUT_ROOT --out audit/review2/tool12 --jobs 2
```

`--resume` explicitly reuses completed scope summaries and regenerates comparisons; omit it for fresh analysis. `--scopes` selects a diagnostic subset and does not claim twelve-project completion. `arguments.json` records each scope's actual package arguments; `comparison.json` includes baseline SHA-256 hashes, exact differing tuples, per-kind totals and parsed Table 3 cells. `final-comparison.log` is the final comparison transcript. Actual scope outputs, batch sources/logs/TSVs and sampling lists are retained here. Public validation documentation contains no private input paths.

Final verification: all 40 historical input hashes and all 1,160 scope-labelled olean metadata entries match the prior replay inventory (1,158 distinct module/toolchain pairs). The final 19-test run passes on Python 3.6.8. The final release scrub finds zero private or credential hits; the sole lexical path-pattern exception is a public conference URL in registry data. See `postflight.json`, `unit-tests-final.log` and `release-scrub.json`.
