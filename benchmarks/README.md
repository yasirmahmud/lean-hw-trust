# Certification-cost benchmarks

Prepared by Task B on 2026-12-06. Paths below are relative to the project root `$ROOT`. `benchmarks/manifest.csv` records every data file, source and bit width/AIG header/CNF dimensions; `benchmarks/SHA256SUMS` fixes their bytes. This preparation is a smoke test, not a timing campaign.

## AOKI multipliers

`aoki/`: **192 binary AIGER circuits, each with 64-bit operands** (128 inputs, 128 output bits, no latches), and the original `README.txt`.
`aoki-4/`: **two binary AIGER circuits with 4-bit operands**, `sp-ar-rc-4.aig` and `bp-ar-cl-4.aig`, and their original `README.txt`. These are the artifact's small smoke examples; no 8- or 16-bit cases occur in that artifact.

Immediate source: Kaufmann–Saccomani, *Composing SAT and Algebraic Certificates in Lean for End-to-End Circuit Verification*, artifact DOI [10.5281/zenodo.24584511](https://zenodo.org/records/24584511), archive `pac-sat-lean.zip`, members `tacas27-pac-sat-lean/benchmarks/aoki/*` and `benchmarks/aoki-4/*`. Files here are byte-for-byte copies of those extracted members.

The artifact's original provenance points to the [AOKI arithmetic module generator](https://www.ecsis.riec.tohoku.ac.jp/topics/amg/). Cite Naofumi Homma, Yuki Watanabe, Takafumi Aoki and Tatsuo Higuchi, “Formal Design of Arithmetic Circuits Based on Arithmetic Description Language,” IEICE Transactions 89-A(12), 3500–3509 (2006). The filenames encode partial-product generator, accumulator and final adder. The artifact README records this original synthesis command:

```sh
yosys -p "hierarchy -auto-top -check" -p flatten -p techmap -p stat -o mult.blif mult.v
```

The upstream README does not give the final BLIF-to-AIG command; it is not reconstructed here. These AIGER files are derived from the generator's Verilog; the generator authors provide no warranty for the correctness of those derived files. Preserve the upstream README and this distinction when reporting results.

Artifact acquisition was coordinated through `artifacts/kaufmann_saccomani/TASK_B_DOWNLOAD_STATUS.txt`. The ZIP index reveals a 1.7 GB bundled Docker image; it was omitted. A downloaded prefix covers the reference results and benchmarks; a byte-range suffix covers all source files. The extracted 2223 non-Docker files passed their ZIP CRC32 checks. `tools/logs/artifact-extracted-manifest.json` records each extracted file's SHA256. The complete ZIP's published MD5 (`8d58272ce3b8cf2fa9a20c6fdce87385`) was **not** checked, because the Docker bytes were not downloaded. Range caches are not complete ZIP archives.

Exact acquisition/extraction commands (the first prefix transfer was stopped after the benchmark region was fully received):

```sh
curl -L --fail --retry 3 -o artifacts/kaufmann_saccomani/pac-sat-lean.zip \
  https://zenodo.org/api/records/24584511/files/pac-sat-lean.zip/content
# Stop transfer after byte 20774892; rename retained prefix:
mv artifacts/kaufmann_saccomani/pac-sat-lean.zip artifacts/kaufmann_saccomani/pac-sat-lean.zip.prefix
curl -sSL --fail --retry 3 -r 1727645077-1730807971 \
  -o artifacts/kaufmann_saccomani/pac-sat-lean.zip.suffix \
  https://zenodo.org/records/24584511/files/pac-sat-lean.zip
curl -sSL --fail -r 1730490671-1730807971 \
  -o tools/logs/zenodo-central-directory.bin \
  https://zenodo.org/records/24584511/files/pac-sat-lean.zip
python3 tools/extract_artifact_B.py
cp -a artifacts/kaufmann_saccomani/tacas27-pac-sat-lean/benchmarks/aoki benchmarks/aoki
cp -a artifacts/kaufmann_saccomani/tacas27-pac-sat-lean/benchmarks/aoki-4 benchmarks/aoki-4
```

A fully reproducible alternative prefix transfer uses `curl -r 0-20774892` directly into `.zip.prefix`. The actual initial transfer retained extra Docker prefix bytes before it was stopped; those were not extracted.

## EPFL combinational equivalence miters

Source: [lsils/benchmarks](https://github.com/lsils/benchmarks), commit `82d8cc6910419298e713a46644ed59fd3df53038`, checked out at `tools/src/epfl/`. The original arithmetic and random/control suites each contain ten AIGER circuits. All **20** are used. The separately hosted MtM benchmarks are excluded. The upstream MIT license is preserved in `epfl/LICENSE`.

For each source circuit:

- `epfl/original/<name>.aig` is an unchanged source copy.
- `epfl/optimized/<name>.aig` is ABC's optimized version, using the expanded `resyn2` sequence below and preserving I/O names.
- `epfl/miters/<name>.aig` asserts a difference between the two versions: shared positional inputs, XOR corresponding outputs, OR the differences. There are no latches and one output; UNSAT means equivalent. The miter is not SAT-swept or reduced using an equivalence proof.
- `epfl/cnf/<name>.cnf` is ABC's CNF for the asserted miter output. Blank lines are removed because cake_lpr rejects ABC's trailing blank line; clauses and clause order are unchanged.

The 20 designs are `adder`, `bar`, `div`, `hyp`, `log2`, `max`, `multiplier`, `sin`, `sqrt`, `square`, `arbiter`, `cavlc`, `ctrl`, `dec`, `i2c`, `int2float`, `mem_ctrl`, `priority`, `router`, and `voter`. Sizes are recorded per file in the manifest. Two structurally unchanged cases, `arbiter` and `dec`, produce zero-AND, constant-false miters and are retained as sanity cases. The other miters reach up to 358,958 AND gates (`hyp`). Account for the two trivial cases when choosing a measurement subset.

The existing OSS CAD Suite ABC is used: `<home>/bench_v2/tools/oss-cad-suite/bin/yosys-abc`, ABC 1.01 compiled May 6 2026. Yosys is 0.64+187, git `49b4f6d81`. Exact per-file ABC commands, exit codes and preparation times are in `epfl/generation.json`; full output is in `tools/logs/epfl-*.log`.

```sh
git clone --depth 1 https://github.com/lsils/benchmarks tools/src/epfl
# For subsequent reproduction, select the recorded snapshot:
git -C tools/src/epfl fetch --depth 1 origin 82d8cc6910419298e713a46644ed59fd3df53038
git -C tools/src/epfl checkout --detach FETCH_HEAD
python3 benchmarks/generate_epfl.py
```

The script copies originals and runs these commands, substituting each circuit name:

```sh
ABC=<home>/bench_v2/tools/oss-cad-suite/bin/yosys-abc
"$ABC" -c 'read_aiger benchmarks/epfl/original/ctrl.aig; strash; balance; rewrite; refactor; balance; rewrite; rewrite -z; balance; refactor -z; rewrite -z; balance; write_aiger -s benchmarks/epfl/optimized/ctrl.aig'
"$ABC" -c 'miter -n benchmarks/epfl/original/ctrl.aig benchmarks/epfl/optimized/ctrl.aig; strash; write_aiger benchmarks/epfl/miters/ctrl.aig; write_cnf benchmarks/epfl/cnf/ctrl.cnf'
# Python normalization applied to each emitted CNF:
# '\n'.join(line for line in text.splitlines() if line.strip()) + '\n'
```

`miter -n` aligns inputs and outputs by original position. ABC's binary AIGER writer otherwise omits symbols by default, which caused name-based miter construction to fail during an initial attempt; `-s` preserves the optimized circuit's symbols as well. Only the final successful generation is recorded in `generation.json`.

## Sequential benchmarks

HWMCC sequential benchmark sets are relevant for later model-checking certification experiments ([HWMCC](https://hwmcc.github.io/)); **none were downloaded for this task**. The Certifaiger smoke test uses only the example bundled in its source repository.

## Reproduction and smoke tests

```sh
python3 benchmarks/update_manifest_B.py
(cd benchmarks && sha256sum -c SHA256SUMS)
python3 tools/smoke_B.py
```

Smoke commands, expected/actual exit codes and wall times are saved in `tools/logs/smoke-commands.json`; per-tool logs are `tools/logs/smoke-*.log`. Every individual smoke invocation has a 55-second timeout. All generated smoke proofs are under `tools/smoke/`. CaDiCaL's ASCII LRAT for `epfl/cnf/ctrl.cnf` is checked by cake_lpr and lrat-check; Kissat's DRAT is checked by drat-trim. AMulet2 certifies `aoki-4/sp-ar-rc-4.aig`; Pacheck2 checks the PAC proof and target. The older C Pacheck is tested on its own bundled example because it predates AMulet2's current proof format. An additional compatibility probe with AMulet2 `-p1` also fails at the first `%` rule (`tools/logs/smoke-pacheck-expanded.log`); Pacheck2 is required for these current certificates.

Certifaiger generates nine combinational obligations for its bundled `tests/01_model.aag` and `tests/01_witness.aag`. ABC ORs them together and emits a CNF; CaDiCaL proves that CNF UNSAT, and cake_lpr checks the LRAT proof. This explicitly discharges all obligations as well as testing their generation.

TalisMan2 also verifies the same 4-bit circuit and writes its artifact-format LPAC certificate (`tools/smoke/sp-ar-rc-4.talisman.lpac`). This smoke checks verification and certificate generation; that custom certificate was not independently checked outside Lean here. The Lean development is available to Task A in the shared extracted artifact.
