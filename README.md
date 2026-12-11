# lean-hw-trust

Companion repository, audit tool, living landscape registry, and reproduction artifact for:

> **How Much Can You Trust a Lean 4 Hardware Proof? Trust Boundaries, Ecosystem Audit, and Certificate-Checking Costs**  
> Yasir Mahmud (2026)

This repository contains:
- **`tool/lean-trust-audit/`** — the released dependency-free Python package (`v0.1.0`, Apache-2.0) that computes Lean Proof Trust Profiles (`C0`–`C3`), runs kernel replay, drafts five-line Trust Statements, and enforces CI policies on any built Lake project.
- **`registry/`** — the living registry of Lean 4 hardware works (`works.csv`, CC BY 4.0, 32 works as of 2026-12-07), with a schema validator and pull-request workflow for community additions.
- **`audit/`**, **`cost/`**, **`benchmarks/`**, **`taxonomy/`**, **`paper/`** — the scripts, measured data, kernel-replay records, and paper-generation pipeline that regenerate every generated number, table, and figure in the paper.

It does **not** redistribute third-party sources (the twelve audited Lean projects, the PacSat
artifact, the EPFL and AOKI benchmarks), build outputs (`.lake/`), solver binaries, or the large
intermediate files of Experiment 2 (CNFs, LRAT/PAC proofs, generated Lean files, per-step logs).
`audit/pins.csv` and `cost/EXTERNAL_TOOLS.csv` specify exact upstream versions and checksums.

## Quick start

### 1. Audit any built Lean 4 Lake project (`lean-trust-audit`)

```sh
python3 -m pip install ./tool/lean-trust-audit
lean-trust-audit audit /path/to/your-lake-project --out trust-audit --jobs 2
lean-trust-audit replay /path/to/your-lake-project --self-test --out trust-audit
lean-trust-audit ci /path/to/your-lake-project --fail-on C0 --require-replay --self-test --out trust-audit
```

See [`tool/lean-trust-audit/README.md`](tool/lean-trust-audit/README.md) for full documentation, Trust Statement generation, and CI integration.

### 2. Browse or contribute to the Lean 4 Hardware Works Registry

See [`registry/works.csv`](registry/works.csv) and [`registry/CONTRIBUTING.md`](registry/CONTRIBUTING.md). Before opening a pull request, run:

```sh
cd registry && python3 scripts/validate.py
```

### 3. Regenerate the paper's numbers, tables, and figures

```sh
python3 cost/analyze.py
python3 audit/scripts/trust_summary.py
python3 audit/scripts/make_project_levels.py
(cd paper && python3 gen/make_all.py)
```

## License

- **Code** (audit tool, scripts, cost drivers, paper generators): [Apache License 2.0](LICENSE)
- **Data and Registry** (CSV/TSV/JSONL datasets, manifests, `registry/works.csv`): [CC BY 4.0](LICENSE-DATA) (see `LICENSE-DATA` for third-party attribution notes)

`MANIFEST.tsv` lists repository files with their sizes and SHA-256 checksums.

## Layout

| Path | Contents |
|---|---|
| `audit/` | Experiment 1 (trust audit): scripts, pins, build and proof-target records, per-theorem axiom closures and the aggregated classes |
| `cost/` | Experiment 2 (cost of certification): drivers, raw per-run records (`*.jsonl`), analysed tables (`cost/results/*.csv`), the sp-ar-rc multiplier generator, external tool versions |
| `benchmarks/` | Benchmark provenance only: manifest with SHA-256 of every benchmark file, the EPFL regeneration script |
| `taxonomy/` | The 32-work taxonomy (`taxonomy.csv`), classification notes, bibliography |
| `audit/kernel_replay/` | Kernel replay of every counted module (`leanchecker`, or the validated replay adapter in `replay/` for nightly-2025-12-01 and v4.24.0): `REPORT.md`, `summary.tsv` (1,158 module/toolchain pairs, 14,294 theorems, 0 rejections), per-module results and the driver scripts (provenance record, host paths scrubbed) |
| `audit/review2/` | Released `lean-trust-audit` run on all twelve projects: `tool12/REPORT.md` (first run, sampling and C0-path evidence), `tool12b/comparison.json` (final theorem-by-theorem comparison after the `ctorIdx` fix; the one remaining class difference is the Lean-MLIR override `Com.rec'`), per-scope `crosscheck-samples.json`, and the 20-test log |
| `tool/lean-hw-audit/` | The research version of the audit tool used for the paper, its fixtures and its validation on all projects |
| `tool/lean-trust-audit/` | The released package (v0.1.0, Apache-2.0): `audit`, `replay`, `statement`, `ci`; see its `README.md` and `VALIDATION.md` |
| `registry/` | The living landscape registry (`works.csv`, CC BY 4.0) with its schema validator and contribution guide |
| `paper/` | `gen/make_all.py` and `gen/make_cost.py`, plus the generated outputs as used in the paper (`gen/numbers.tex`, `tables/*.tex`, `fig/*.pdf`) for comparison |

## Paths and environment variables

All scripts locate the bundle from their own position. Scripts that need third-party sources or
binaries look for them under a *workspace root*, which defaults to the bundle root:

| Variable | Default | Used for |
|---|---|---|
| `LHW_ROOT` | bundle root | workspace root: `artifacts/<project>` (checked-out projects), `benchmarks/`, `tools/bin/`; Experiment 1 and 2 outputs are written below it |
| `LHW_BIN` | `$LHW_ROOT/tools/bin` | `cadical`, `kissat`, `cake_lpr`, `lrat-check`, `amulet2`, `amulet2-lean`, `pacheck2` |
| `YOSYS`, `YOSYS_ABC` | `yosys`, `yosys-abc` on `PATH` | multiplier synthesis, ABC `cec`, EPFL `resyn2` |
| `PACSAT_DIR` | `$LHW_ROOT/artifacts/kaufmann_saccomani/tacas27-pac-sat-lean/src/pac_sat_lean` | the built PacSat Lean project (Experiment 2 Lean checks) |
| `LHW_LEAN_CC`, `LHW_LEAN_AR` | unset | optional C compiler/archiver substitute for hosts whose glibc is too old for the toolchains' bundled clang (see `audit/host/lean-cc-wrap`) |

Elan is expected at `~/.elan/bin`. Paths inside the data files were rewritten: `$ROOT` stands for
the original workspace root, `<home>` for the original home directory. The two measurement hosts
are called `host-a` and `host-b` throughout.

## Hardware and software used

Two shared Linux servers (RHEL 8.10, glibc 2.28, kernel 4.18), each with an AMD EPYC 7662
(64 cores) and 503 GB RAM. `host-a` runs with simultaneous multithreading off (64 hardware
threads), `host-b` with it on (128). Both were loaded by other users during the runs, which is why
Experiment 2 reports CPU time (user + system, GNU `time`) and peak RSS rather than wall time.
Experiment 1 ran on `host-a` (at most 16 cores, `LEAN_NUM_THREADS=4` per scope). Lean toolchains
are pinned per project (`audit/pins.csv`); external tool versions are in `cost/EXTERNAL_TOOLS.csv`.
Analysis scripts run under Python 3.6 or newer; the figures need matplotlib (3.11 was used).

## What produces each part of the paper

Everything marked *gen* is written by `paper/gen/make_all.py` (which calls `make_cost.py`) into
`paper/gen/numbers.tex` (all `\newcommand` macros), `paper/tables/` and `paper/fig/`.

| Paper item | Produced by | From data |
|---|---|---|
| Table "Trust classes" (`tab:audit`, `tables/audit_summary.tex`) | gen | `audit/trust/summary.csv`, `audit/trust/project_levels.csv` |
| Figure "Trust classes per project" (`fig/trust_bars.pdf`) | gen | `audit/trust/summary.csv` |
| `\nUser`, `\nKernel`, `\nBvd`, `\nNative`, `\nCustom`, `\nSorry`, `\nSkipped`, `\pctKernel`, `\nKernelOnlyProjects` | gen | `audit/trust/summary.csv` |
| `\nAudited`, `\nGenerated` | gen | row counts of `audit/trust/<scope>.tsv` (+8 manually recorded rows, see `trust_summary.py`) |
| `\nCrossChecks`, `\nMismatch` | gen | the `crosschecked N ... mismatches M` lines in `audit/trust/*.log` |
| `\nBuildOk`, `\nToolchains`; appendix table `tab:corpus` (`tables/corpus.tex`) | gen | `audit/build_log.csv` |
| Appendix table `tab:levels` (`tables/levels.tex`) | gen | `audit/trust/project_levels.csv` (written by `audit/scripts/make_project_levels.py`, which encodes the manual model-connection judgments) |
| Documented vs supplemental split; failing supplemental modules | `audit/scripts/build/report_stage2_A.py` | `audit/proof_targets.csv`, `audit/proof_targets_ci_split.csv`, `audit/stage2/*.result.json` |
| `sorry` modules, custom axioms, `native_decide` via project `@[implemented_by]` (Experiment 1 section) | `audit/scripts/trust_summary.py` | `audit/trust/summary.csv` columns `sorry_modules`, `custom_axioms`, `native_via_project_impl`, `impl_constants`; per theorem in `audit/trust/theorems_classified.tsv` |
| Native code actually evaluated (constructor-index functions; LNSym LRAT checker only) | `audit/scripts/native_impl_check.py` | `audit/trust/_native_impl_*.log` |
| Source-scan counts (`debug.skipKernelTC`, `@[extern]`/`@[implemented_by]`, declared axioms) | `audit/scripts/source_scan.py` | `audit/trust/source_scan.csv` |
| Taxonomy grid and appendix longtable (`tables/taxonomy_grid.tex`, `tables/taxonomy_full.tex`), `\nTaxonomy`, `\nTaxLLM`, `\nTaxRepoOnly` | gen | `taxonomy/taxonomy.csv` |
| Table "Experiment 2 at a glance" (`tables/cost_summary.tex`), all `\epfl*`, `\aoki*`, `\sweep*`, `\probe*`, `\var*`, `\base*` macros | gen (`make_cost.py`) | `cost/results/*.csv` |
| Appendix tables `tab:epfl`, `tab:aoki` (`tables/cost_epfl.tex`, `tables/cost_aoki.tex`) | gen | `cost/results/epfl.csv`, `cost/results/aoki.csv` |
| Figures `fig/cost_checkers.pdf`, `fig/cost_mult.pdf` | gen | `cost/results/{epfl,sweep_cec,aoki,sweep_alg}.csv` |
| `cost/results/*.csv` themselves | `cost/analyze.py` | the `*.jsonl` records under `cost/` and `cost/epfl/controls/{controls.json,baselines.jsonl}` |
| Negative control (tampered LRAT proof rejected) | `cost/epfl_cec.py` | `cost/epfl/controls/` |
| Tool validation (tool section: exact agreement on three projects, cross-checks, runtimes) | `tool/lean-hw-audit/test/run_tests.sh` | `tool/lean-hw-audit/test/results/comparisons.json` |

## Rerunning

From the bundle root unless stated otherwise.

### Regenerate the paper's numbers, tables and figures (minutes, no external tools)

```sh
python3 cost/analyze.py          # cost/results/*.csv from the *.jsonl records
python3 audit/scripts/trust_summary.py      # audit/trust/summary.csv + theorems_classified.tsv from the closures
python3 audit/scripts/make_project_levels.py
cd paper && python3 gen/make_all.py         # gen/numbers.tex, tables/*.tex, fig/*.pdf
```

The committed outputs under `paper/` are the ones the paper was built from; a rerun should
reproduce them (labels for the measurement hosts read `host-a`/`host-b`).
`trust_summary.py` re-checks `debug.skipKernelTC` in project sources when the projects are present
under `$LHW_ROOT/artifacts/`; without them it reports no kernel-skipped theorems, which matches
the audited commits.

### Experiment 1 from scratch (hours of builds; several projects depend on Mathlib)

1. Check out each project in `audit/pins.csv` at the listed commit into `$LHW_ROOT/artifacts/<project>`
   (the directory names used by `audit/stage2/plans.json`). PacSat is the Zenodo record
   10.5281/zenodo.24584511 (`pac-sat-lean.zip`, MD5 in `audit/pins.csv`), extracted to
   `artifacts/kaufmann_saccomani/tacas27-pac-sat-lean/`.
2. Build each scope with its pinned toolchain using the commands in `audit/proof_targets.csv`
   (documented targets first, then the remaining proof modules one at a time). The scripts we
   used to drive and log the builds are in `audit/scripts/build/`; they are a record of what ran
   on our hosts, not a turnkey installer.
3. Run the audit and the aggregation:
   ```sh
   python3 audit/scripts/trust_audit.py                 # all scopes, or name some
   python3 audit/scripts/native_impl_check.py LNSym sparkle lean-mlir
   python3 audit/scripts/source_scan.py
   python3 audit/scripts/trust_summary.py
   ```
   `systolic-abft-checker` has no Lake project and the PacSat example is compiled outside the
   library; `trust_summary.py` adds their 8 rows from the projects' own checks.

Alternatively, `tool/lean-hw-audit/lean-hw-audit <built project dir>` performs the same audit
per project (see `tool/lean-hw-audit/README.md`); `tool/lean-hw-audit/test/run_tests.sh`
re-validates it against `audit/trust/` on three projects.

### Experiment 2 from scratch (days of CPU)

1. Build or install the tools in `cost/EXTERNAL_TOOLS.csv` and place them in `$LHW_BIN`
   (`cost/external_tools/` has the build script we used). Set `YOSYS`/`YOSYS_ABC` if they are
   not on `PATH`.
2. Build the PacSat Lean project (`lake build` in `$PACSAT_DIR`, toolchain v4.31.0).
3. Benchmarks: copy the AOKI files from the PacSat artifact into `benchmarks/aoki/` and
   `benchmarks/aoki-4/`, and regenerate the EPFL pairs with `benchmarks/generate_epfl.py`
   (EPFL suite at the commit in `benchmarks/README.md`). Check them with
   `sha256sum -c benchmarks/SHA256SUMS`.
4. Run the drivers (each script records which host it ran on):
   ```sh
   cost/epfl/run_full.sh        # EPFL, all tiers (paper: host-b; designs that do not finish)
   cost/run_epfl_l07.sh         # EPFL, 3 repeats (paper: host-a, the medians in tab:epfl)
   cost/mult/run_aoki.sh        # AOKI 64-bit selection + 4-bit designs (host-a)
   cost/mult/run_sweep2.sh      # sp-ar-rc width sweep, CEC vs Yosys, probes (host-b)
   cost/run_mult_l07.sh         # algebraic sweep, 3 repeats (host-a)
   cost/variance/run_var.sh     # variance subset (host-a)
   python3 cost/baseline.py 5   # Lean import baseline, once per host
   python3 cost/analyze.py
   ```
   Timeouts: 1 h per external step, 2 h per Lean check; every step single-threaded.
   The sp-ar-rc generator is `cost/tools/gen_mult.py`.

## Notes on the data

- `audit/trust/<scope>.tsv`: one line per theorem: name, module, `documented|supplemental`,
  comma-separated axiom closure. `MARK.bv_decide` and `MARK.impl.<const>` are markers added by
  the audit (closure reaches bv_decide's checker / a project `@[implemented_by]`/`@[extern]`
  constant), not axioms. `.b<N>` files are import-conflict batches, merged into `<scope>.tsv`.
- `audit/trust/theorems_classified.tsv`: the class assigned to every user-level theorem.
- `cost/**/*.jsonl`: one record per instance and run; `steps.<name>` holds exit code, timeout
  flag, wall/user/sys/CPU seconds and peak RSS (MB). The `log` fields point into work
  directories that are not part of the bundle.
- `cost/results/epfl_host_b.csv` is the single-run EPFL table on host-b; `epfl.csv` merges the
  host-a medians over it. The `sweep_v1_*` files are the first, stopped sweep design, kept for
  reference.

## Citation

If you use `lean-trust-audit`, the Lean 4 hardware works registry, or the audit/cost data from this repository, please cite:

```bibtex
@misc{mahmud2026leanhwtrust,
  title  = {How Much Can You Trust a Lean 4 Hardware Proof? Trust Boundaries, Ecosystem Audit, and Certificate-Checking Costs},
  author = {Yasir Mahmud},
  year   = {2026},
  url    = {https://github.com/yasirmahmud/lean-hw-trust}
}
```
