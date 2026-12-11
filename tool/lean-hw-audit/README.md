# lean-hw-audit

A single-file, Python 3.6+ standard-library audit for an **already built** Lake
project. No network, package installation or rebuilding is performed. Run it
with the project's pinned Lean toolchain already installed in `ELAN_HOME`
(default `~/.elan`). Sources and build products are read only; output goes into a separate directory.
An output subdirectory inside the project is excluded from the source scan.
Lake files and manifests are read as data, never executed.

```sh
python3 tools/lean-hw-audit/lean_hw_audit.py artifacts/lambda-hdl \
  --out tools/lean-hw-audit/out/lambda-hdl
python3 tools/lean-hw-audit/lean_hw_audit.py artifacts/LNSym \
  --lib Specs Correctness Proofs Arm Tactics --jobs 2 \
  --out tools/lean-hw-audit/out/LNSym
```

The executable shortcut `tools/lean-hw-audit/lean-hw-audit PROJECT_DIR ...`
accepts the same arguments. The Python file also works when copied alone.

`PROJECT_DIR` is the built Lake project directory. By default the tool walks
its own `.lake/build/lib/lean` tree, selecting built modules beneath its
literal `lean_lib` roots. Dependencies' modules are never selected as audit
roots. `--lib LIBNAME ...` restricts to literal library roots (or given module roots); `--modules M ...`
overrides discovery with exact names (missing oleans are errors).
`--documented M ...` assigns exact module names the documented label; other
selected modules are supplemental. All selected modules are documented by
default. Output module labels omit guillemet quoting; generated Lean imports
restore the required quoting. Quote names containing Lean guillemets or shell metacharacters.

`--extra-path DIR ...` adds out-of-Lake olean directories, relative to the
project or absolute. Select those modules explicitly, for example:

```sh
python3 tools/lean-hw-audit/lean_hw_audit.py artifacts/LeanHardware \
  --modules ISA Pipeline Refinement \
  --extra-path case_cpu/lean case_cpu/bridge case_cpu/memory/lean \
  --out tools/lean-hw-audit/out/case-cpu
```

Default output: `./lean-hw-audit-out`. `--jobs 1|2` controls Lean worker
threads (default 1); there is only one Lean subprocess at any time. On this
host the tool uses `tools/bin/lean-cc-wrap` when available, `/usr/bin/ar`, an
unlimited stack and `--tstack=1000000`. An explicit `LEAN_CC` is preserved when
that wrapper is absent. `LEAN_PATH` includes extra paths, the own build tree,
manifest dependency build trees and existing environment entries.

The tool computes a memoized transitive axiom closure of each non-internal
**theorem** in the selected modules: types, theorem/definition/opaque values,
and inductive constructors. Every 25th theorem (starting at the first in each
batch) is checked against `Lean.collectAxioms`. Conflicting imports are split
into batches using source imports, with bisection as a fallback. All batches
must succeed; a closure mismatch is a tool error.

Classification uses the weakest finding: `sorry > custom_axiom >
kernel_skipped > native_decide > bv_decide > kernel`. The standard kernel
axioms `propext`, `Classical.choice`, and `Quot.sound` are accepted. `bv_decide`
is recognized through its native auxiliary axiom or `Lean.ofReduceBool` with
a `Std.Tactic.BVDecide.*` closure marker. Compiler-generated lemma names are
filtered with the original Experiment-1 regex. Sources are scanned for
`debug.skipKernelTC` and trust-sensitive declarations/tactics, ignoring nested
comments and string literals. For native auxiliary axioms with project
`implemented_by`/`extern` closure markers, a second Lean pass examines the
**evaluated code closure alone**. Private constants are found through
`env.constants`, preserving their internal numeric name components.

Outputs:

- `theorems.tsv`: theorem, module, documented/supplemental kind, class, axioms.
- `summary.json`: overall/module/kind counts, cross-checks, skipped theorems,
  custom axiom dependents, sorry theorems, precise native findings, source scan,
  runtime, import batches and missing source mappings.
- `REPORT.md`: compact module-level non-kernel findings. Full theorem names and
  closures remain in the TSV/JSON. Batch `.lean`, `.tsv`, `.log` files retain
  diagnostic evidence. Failed runs emit `error.json` and invalidate previous
  public outputs in the same output directory.

Exit codes for CI:

| Code | Meaning |
| --- | --- |
| 0 | All retained theorems kernel-only or `bv_decide` |
| 1 | Any `sorry`, custom axiom, or kernel checking skipped |
| 2 | `native_decide` present, with none of the code-1 findings |
| 3 | Tool error, missing modules/toolchain, Lean failure or cross-check mismatch |

Argument syntax errors also return code 3. Native findings and
source-scan counts are evidence, and do not independently change the theorem
classification or exit code. In particular an unresolved native-code lookup
is reported explicitly, not treated as evidence that no override was reached.

After `lake build`, a GitHub Actions step can use:

```yaml
- name: Audit built Lean proofs
  run: python3 tools/lean-hw-audit/lean_hw_audit.py ./my-project --out ./lean-hw-audit-out
```

The default step rejects codes 1, 2 and 3. To permit native evaluation as a
policy choice, explicitly handle code 2 in your workflow.

Limitations: this checks **only built modules** and trusts the installed Lean
runtime and oleans; it does not compare oleans to current sources or audit
Lean itself. It cannot detect semantic vacuity, wrong specifications, or
unverified front ends translating hardware to Lean. Definitions that are not
theorems are not independently counted. The generated-lemma name heuristic
can exclude user names that match its regex. Literal Lake roots are supported;
computed roots/globs, custom build directories and unusual manifest layouts
may need `--modules`, `--lib`, and `--extra-path`. Source scans cover all own
nonhidden Lean files, including unbuilt ones, and are lexical evidence rather
than elaborated semantics. `skipKernelTC` detection is conservative for a
standalone file-level `true` setting (even if later reset); scoped `in`
theorem/lemma names are matched lexically. Macro-generated options/declarations
and transitive effects from dependency sources may evade this detection.
Native-code checks follow the original Experiment-1 closure rule; an
`ofReduceBool` use without a named native auxiliary axiom is unresolved.

Run the three baseline regressions sequentially:

```sh
tools/lean-hw-audit/test/run_tests.sh
```

Results and runtimes go to `test/results/comparisons.json`. LNSym reproduces
all 150 stage-2 modules, marking its 54 queried Specs/Correctness/Proofs
modules documented. The PacSat test omits the separately injected archived
multiplier example, explaining the one native theorem in the old project's
combined summary. Tests compare both class counts and theorem-level evidence.

Optional focused regressions (build only the tiny bundled fixture, using the
already installed Lean 4.35 toolchain):

```sh
python3 tools/lean-hw-audit/test/run_smoke.py
```

These cover native override detection, library-name/root resolution, deliberate
import conflicts, all weak classes, scanner handling, and exit codes 1/2/3.
`--verify-recorded` validates saved fixture results without rerunning Lean.
