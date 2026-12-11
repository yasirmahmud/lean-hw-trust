# Release validation — 2026-12-10

All research inputs remained read only. Builds and audit outputs were isolated under the release staging directory. Commands used niceness 10 with at most two Lean worker threads per invocation; concurrent work remained below the requested 16-process limit. No toolchain/binary downloads, commits, publishing, or outbound messages were performed.

## Offline tests

`python -m unittest discover -s tests -v` builds the two small Lake projects with installed Lean 4.36.0, without Mathlib or network dependencies. It covers kernel-only proofs, sorry, proposition axioms, an uninterpreted Nat constant, an arbitrary-Sort axiom, native_decide, a bv_decide goal that actually uses native certificate evaluation, a project implemented_by replacement and its proved-override assertion, Lean's generated constructor-index replacement (not an override), scoped kernel bypass and transitive dependence, scan exclusions, malformed modules, resource bounds, policy allowlists, five-line statements, CLI rejection, and required replay in CI.

Both installed leanchecker and the bundled replay adapter accepted Good and rejected Bad with a kernel type mismatch. The bad fixture is deliberately inserted with kernel checking disabled; rejecting a parse or import error would not satisfy this self-test. Replay of the ordinary fixture passes even though it has sorry and proposition axioms: kernel replay does not reject intended axiom declarations. CI policy handles those independently.

**The original 18 tests passed on Python 3.6.8 and Python 3.11**. Review 2 adds two tests (empty documented selection; generated `ctorIdx`) and moves both fixtures to Lean 4.36, which generates `ctorIdx` replacements; all 20 pass on Python 3.6.8 after the fixes below. The updated suite was not rerun on Python 3.11. Runs are recorded in `validation/unittest-python36.txt` and `validation/unittest-python311.txt`. Source execution supports 3.6; package metadata requires 3.8+. The test suite uses standard-library unittest, not pytest.

## Corpus regression — all twelve projects (review 2)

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
| sparkle | 2288 | 11 | 0 | 196 | 2081 | Exact | 137 / 0 |
| systolic-abft-checker | 19 | 0 | 0 | 0 | 19 | Exact | 2 / 0 |
| wavelet | 564 | 0 | 0 | 0 | 564 | Exact | 36 / 0 |
| **Total** | **14294** | **194** | **1** | **1723** | **12376** | See differences below | **1129 / 0** |

There are **zero theorem identity, module, documented/supplemental-kind or descriptive-category differences**, and every per-kind summary total and all six Table 3 columns agree. Raw scope TSV records agree on complete axiom/marker sets. Against the classified TSV, 14,293/14,294 complete axiom sets agree. The remaining record is the separately archived PacSat theorem `examples.sp_ar_cl_4:Amulet.is_multiplier`: the isolated compiled source reports `[Amulet.is_multiplier._native.native_decide.ax_1_1, Classical.choice, MARK.bv_decide, Quot.sound, propext]`; the recorded classified row has `[Classical.choice, Quot.sound, is_multiplier._native.native_decide.ax_1_1, propext]`. The raw PacSat scope TSV contains the library only, so there is no contradictory raw archived row. This is a recorded archived-example extraction difference, not a theorem or checking-class difference; the theorem remains native_decide/C2. The unchanged isolated source and its build provenance are recorded by the earlier replay audit. No baseline row was changed and no namespace/marker normalization hides this difference.

The first run (`audit/review2/tool12/`) gave 13 Sparkle theorems C1 because they reach the `Sparkle.IP.RV32.Opcode.ctorIdx` and `Sparkle.IP.RV32.ALUOp.ctorIdx` replacements. Lean generates these for every multi-constructor inductive type (`T.ctorIdx` implemented by `T.ctorIdx._impl`, which only applies the runtime primitive `getObjTagNat`), so they are compiler helpers, as the paper treats them. The native pass now recognizes exactly that generated pair; a fixture test covers it. The rerun (`audit/review2/tool12b/`, recomputing all three Sparkle scopes and reusing the other scopes' summaries, which the change cannot affect because none of them had a C1 result other than Lean-MLIR's) classifies all 13 as C2 and agrees exactly on Sparkle.

One default C1 result remains where the recorded paper assigns C2: the Lean-MLIR theorem `ToyRegion.P2.rewriteDidSomething` reaches the project override `Com.rec'`. The paper reviews its equality theorem `Com.recAux'_eq`. The package deliberately requires a supplied replacement-equality assertion rather than inferring that review; with `--proved-override "Com.rec'"` the theorem is C2, matching the paper. Its default C1 classification is a conservative, reproducible difference. `audit/review2/tool12/override-evidence.log` prints the built equality theorem and confirms that its only axioms are `propext` and `Quot.sound`. The theorem identity and expected/actual classes are preserved in `audit/review2/tool12b/comparison.json`. No override assertion was silently supplied. The recorded `theorems_classified.tsv` contains descriptive categories, not C-code columns; expected C-codes are derived using the same category mapping as `audit/trust/make_project_levels.py`, and compared theorem by theorem. The project-level recorded ranges are consistent with these derived counts; M/T/A boundaries remain human judgments.

The strict runner intentionally exits 1 because these two documented differences remain; `audit/review2/tool12b/comparison.json` retains `passed: false`. This is not an unqualified exact-agreement claim.

The Lean loop visits `auditMods` in batch order, then `env.constants.map₁.toList` in the pinned environment's map order for each module. It skips internal names, non-theorem constants, and declarations owned by another module. It increments `n` for each remaining theorem and samples when `n % 25 == 1`: ordinals 1, 26, 51, and so on. The counter resets for every successful import batch. Thus the nominal rate is 4%, with `ceil(N/25)` checks per nonempty batch. Sampling occurs **before** Python's generated-lemma regex filter; excluded generated lemmas can be sampled. It is neither random nor a sample of the retained theorem list. The comparison removes `MARK.*` analysis markers, then checks both inclusions against `Lean.collectAxioms`, i.e. axiom-set equality. Failed import attempts contribute no completed checks.

Every actual sampled theorem, module, batch ordinal, and generated-exclusion flag is listed in each scope's `crosscheck-samples.json`. These files reconstruct the precise sample from the successful batch TSV emission order. There are 1,129 completed checks and zero mismatches; this denominator includes generated theorems. Sparkle's project total folds root, IP and sidecar samples together.

Real corpus C0 evidence is enumerated in `c0-evidence.json`: LNSym 14 sorry dependents; Sparkle 11; Lean-MLIR 68; Graphiti 81. All are C0. All 16 dependents of `Test.Rover.AxBoundedModelCheck`, the `hashMap_missing` dependent, the `WidthGeneralize.Tactic.specializeAxiom` dependent, and both Graphiti `bijectivePortRenaming_inverse` dependents are C0. The first, second and Graphiti axioms assert propositions; `specializeAxiom` inhabits arbitrary Sort and is C0 for that stronger reason. The Sparkle macro-generated `counter8_en.Verify.auto_assert_0` contains `sorryAx` and is C0.

Sail's source scan reports 75 axiom declarations, but its only retained theorem has an empty axiom set and remains C3. This corpus does not demonstrate a theorem *using* those primitives; the offline uninterpreted-constant fixture separately verifies that an inhabited-type primitive does not lower the class. Categories distinguish all 421 bv_decide results from 1,303 native_decide results; the 53 mixed LeanHardware results retain the recorded native_decide precedence. The Lean-MLIR legacy pass resolves all 34 bv_decide cases and explicitly finds its project override.

`ci` on Sparkle's `Sparkle.Verification.CounterProps`, with neither `--replay` nor `--require-replay`, exits 1 and rejects exactly `counter8_en.Verify.auto_assert_0`; see `ci.log`, `ci.exit` and `ci-sparkle/summary.json`. There are **no kernel_skipped records in the recorded twelve-project corpus**. Kernel-bypass detection is therefore exercised by the scoped/transitive bypass and Good/Bad unit fixtures, not claimed as a positive real-data result. Their successful kernel rejection is part of the 20-test log.

The package's legacy native analysis previously returned unresolved for every `Lean.ofReduceBool` use without a named auxiliary axiom, giving all 35 Lean-MLIR native-backed theorems C1. It now follows the entire theorem proof closure, including replacement bodies, as a conservative superset of evaluated code. This establishes absence of project overrides for the 34 bv_decide results (now C2) and identifies `Com.rec'` in the remaining theorem. Named auxiliary axioms retain their original, narrower code-cone traversal. A missing lookup still fails closed. The affected native pass was rerun against the actual Lean-MLIR environment; `lean-mlir/native-final/` contains its final generated query and results.

The CLI now accepts an empty `--documented` list, allowing fully supplemental scopes such as Sparkle-IP to be audited without relabeling outputs. A new integration test verifies this behavior. The original 18 tests plus that regression test and the `ctorIdx` fixture test pass (20 total). The unittest scratch root can now be set through `LEAN_TRUST_AUDIT_TEST_TMPDIR`; final test outputs are under this report's directory.

The new portable `tests/regression_all.py` relocates the earlier replay inventory under INPUT_ROOT, uses explicit module selections, includes all raw batch TSVs, and compares against the classified TSV, per-kind summary CSV, and Table 3. Dependency search paths are separated from own-code inventories. Initial attempts that mistakenly put dependency roots in the project inventory exceeded Lean elaboration recursion depth; corrected attempts are used for the final comparison. Initial logs are retained under `initial-attempts/`. Graphiti needed four successful import batches; LeanHardware needed two. These splits are handled by the package without modifying any input module.

Run `python3 -B tests/regression_all.py INPUT_ROOT --out OUTPUT --jobs 2` under `nice -n 10`. The runner needs the recorded trust and replay inventories plus existing isolated builds beneath INPUT_ROOT. All outputs go to OUTPUT; no project is rebuilt. All 14 scopes were reproduced. Detailed machine-readable comparisons and the review report are retained under `audit/review2/tool12/` in the audit checkout. The three-project runner remains available for its original smoke check. No M/T/A boundary or replacement equality is inferred by the tool.

## Registry and packaging

The registry schema validator accepts all **32 works**. The public taxonomy fields are preserved, with 12 audited identities and 12 paper-supplied profiles. All public field values are unchanged. Unknown profile cells remain empty. See `validation/registry-check.json`.

The setuptools source distribution was built offline using Python 3.11 and installed setuptools 65.5.1. Console scripts are declared for both names; the distribution includes the replay resources and fixture sources. The installed packaging environment lacks the `wheel` build dependency, so a standard wheel build/installation could not be completed locally. The build requirements explicitly include `wheel`; the author should run `python -m build` and an isolated wheel installation in a normal release environment before upload. No missing build dependency was downloaded.

## Review limits

The corpus audit covers all twelve projects using eight installed pinned toolchains (4.24, 4.29, 4.31, 4.32.1, 4.34.1, 4.35, 4.36 and nightly-2025-12-01). Replay/adapter fixture APIs are exercised with Lean 4.36 (earlier runs: 4.35); this review does not claim replay-backend support on every corpus toolchain. Other toolchains may require adapter/API updates and fail closed. Local composite-action syntax and example contents were reviewed; GitHub-hosted execution was not performed. No boundary classification or replacement equality claim is mechanically certified.

Release files are scrubbed after removing generated build products, local-path diagnostic logs, caches and packaging metadata. The final scrub result is recorded in the parent `RELEASE_NOTES.md`.
