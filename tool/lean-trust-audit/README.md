# lean-trust-audit

**Lean Proof Trust Profiles for any built Lake project.** Python standard library only; no rebuilds or toolchain downloads. Version 0.1.0. Apache-2.0.

## Two-minute quick start

With Python 3.8+ and your project's pinned Lean toolchain already installed through elan:

```sh
# Run in your Lean project's directory after its normal build.
lake build
python -m pip install /path/to/lean-trust-audit
lean-trust-audit audit . --out trust-audit --jobs 2
lean-trust-audit replay . --self-test --out trust-audit
lean-trust-audit ci . --fail-on C0 --require-replay --self-test --out trust-audit
```

After the author's PyPI release, `pip install lean-trust-audit` replaces the local installation. The source checkout also runs without installation: `python -m lean_trust_audit ...`. The implementation is exercised on Python 3.6, though package installation requires Python 3.8+. `lean-hw-audit` is an alias console script using the same subcommands.

Read `summary.md` first, then `theorems.tsv` and `summary.json`. `source_scan.json` records lexical evidence including unbuilt sources. Batch Lean sources, TSVs and logs preserve diagnostics. Audit/replay inputs are read only; all generated files go to `--out` (default `./lean-trust-audit-out`). Lake configuration and manifests are read as data. Set `ELAN_HOME` to override elan's default directory. The project's `lean-toolchain` selects an already installed toolchain directly, so an absent pin is an error rather than a download. Existing `LEAN_CC` and `LEAN_AR` are preserved; `--lean-cc COMMAND` overrides the former. No server-specific wrapper is assumed.

## Trust profile

A profile is **C/B**, checking / boundary. Standard kernel axioms `propext`, `Classical.choice` and `Quot.sound` are permitted. The weakest dependency determines the checking class.

| Checking class | Trusted base | /M | /T | /A |
| --- | --- | --- | --- | --- |
| C0 | sorry, unproved proposition/arbitrary-Sort axiom, or kernel bypass | C0/M | C0/T | C0/A |
| C1 | Native execution reaches an unproved project `@[implemented_by]` or `@[extern]` replacement | C1/M | C1/T | C1/A |
| C2 | Native execution adds only compiler + runtime, including `native_decide` without project overrides and `bv_decide`; the runtime includes Lean core-library `@[extern]`/`@[implemented_by]` code and compiler-generated replacements such as `T.ctorIdx` | C2/M | C2/T | C2/A |
| C3 | Kernel-only, with the standard axioms | C3/M | C3/T | C3/A |

M: about a Lean model without a claimed hardware link. T: connected to hardware by an unverified translator or emitter. A: about the hardware artifact itself, such as netlist bytes. C3/A is an end-to-end profile, still trusting the file-format formalization and specification. Boundary classification requires human judgment and applies equally to non-hardware front ends.

Uninterpreted constants of inhabited types are reported separately and do not lower the class. The type pass checks whether an axiom asserts a proposition; otherwise it seeks a closed `Inhabited` instance without nonstandard axiom dependencies. Failure to establish inhabitance is conservatively C0, so unusual inhabited types without an instance may need a documented intended-axiom policy. Arbitrary-Sort axioms such as `axiom inhabit (α : Sort u) : α` are C0.

`category` in the TSV is independent descriptive evidence: `sorry`, `custom_axiom`, `kernel_skipped`, `native_decide`, `bv_decide`, or `kernel`. Thus an intended uninterpreted constant can have descriptive category `custom_axiom` and profile C3. A source use of `bv_decide` that normalizes to a kernel proof remains C3. `MARK.*` entries are internal closure evidence, not Lean axioms.

## Commands and policy

```sh
lean-trust-audit audit PROJECT --lib MyLibrary --out audit
lean-trust-audit audit PROJECT --modules A.Proofs B.Proofs --documented A.Proofs --out audit
lean-trust-audit audit PROJECT --modules External.Proof --extra-path generated/lean --out audit
lean-trust-audit audit PROJECT --proved-override MyModule.fastFunction --out audit
lean-trust-audit replay PROJECT --modules A.Proofs --self-test --out audit
lean-trust-audit ci PROJECT --fail-on C1 --allow-axiom MyModule.intendedAssumption --replay --self-test --out audit
```

`--lib` selects literal Lake library names/roots; `--modules` selects exact module names. Default discovery walks built own-library roots, excluding dependency roots. `--documented` labels exact module names; other selected modules are supplemental. `--extra-path` is relative to PROJECT unless absolute. `--jobs` is 1–16 (default 1); audit batches and replay invocations run sequentially. Lean worker threads are bounded by that setting. No `.olean` files are written into the project.

The engine follows types, values, opaque definitions, and constructors with a memoized transitive closure. It cross-checks a sample against `Lean.collectAxioms` in every batch. Incompatible imports are separated using a source import graph and bisection. The native pass follows the evaluated code cone, including replacement implementations, and reports reached project replacement names. Dependencies outside the project's build/extra paths are not called project overrides, nor is the `T.ctorIdx` replacement that Lean itself generates for an inductive type (recognized only when its implementation is the generated `T.ctorIdx._impl` that calls `getObjTagNat`). `--proved-override NAME` is the user's assertion of an equality proof, not an equality proof checker; all reached overrides must be marked to move C1 to C2. Unresolved native code cones are conservatively C1 and explicitly flagged.

`audit` exits 0 when analysis completes, even for C0. `replay` exits 0 only when all selected modules pass; failed or not-run modules exit 1. `ci` exits 1 when policy rejects a theorem or requested replay fails. Syntax, missing toolchain/module, Lean failures, and closure disagreement exit 3. `--fail-on C0` (default) rejects C0; C1 rejects C0–C1; C2 rejects C0–C2. `--allow-axiom NAME` changes only CI policy, not the recorded profile, and never permits sorry or kernel bypass. `--require-replay` runs replay and requires every selected module to pass. `--replay` also runs and checks replay, but states no separate policy requirement.

Replay uses the pinned toolchain's `leanchecker` when installed, otherwise the bundled Lean adapter adapted from the research replay audit. `--self-test` builds controlled Good/Bad fixtures under the output directory and requires acceptance of Good and kernel rejection of Bad before checking project modules. No source elaboration is used for project replay. The adapter imports the target's dependencies and submits its stored constants to `Lean.Environment.replay`. Both backends therefore trust imported dependencies unless separately replayed, and skip unsafe/partial declarations according to Lean's replay implementation. Installed `leanchecker` may also check child modules of the requested module prefix. This is an environment-hacking check, not an independent Lean implementation or a proof of native code correctness. Adapter/API compatibility is tested with Lean 4.35 and 4.36; incompatible versions fail closed. See [VALIDATION.md](VALIDATION.md).

## Five-line Trust Statement

```sh
lean-trust-audit statement PROJECT --theorem Fifo.refines --boundary T \
  --translator 'unverified Verilog emitter' --scope 'synchronous functional behavior; excludes timing and faults' \
  --out audit --format md
```

```text
Profile: C3/T
Headline theorems and axioms: Fifo.refines: [propext, Classical.choice, Quot.sound]
Build + replay command: lake build; lean-trust-audit replay PROJECT --modules Fifo.Proofs --self-test
Trusted boundary: Lean model and specification; unverified translator/emitter: unverified Verilog emitter
Scope caveat: synchronous functional behavior; excludes timing and faults
```

`--format tex` emits escaped LaTeX. Repeat `--theorem` or give several names after it. A matching audit in `--out` is reused; remove it to force recomputation after rebuilding. Otherwise the command audits the selected modules and looks up the named theorems. Statement generation reports evidence and commands; it does not claim replay has run. Review the suggested `lake build` command against the project's documented targets. A profile range covers multiple named results. Fill missing translator/scope placeholders before publication.

## CI integration

[action.yml](action.yml) is a composite action for a built project with elan and its pinned toolchain available. [examples/github-workflow.yml](examples/github-workflow.yml) shows setup, build, install, and CI. These files are examples only and have not been published or run on GitHub.

Badge idea: publish a reviewed JSON endpoint for a Shields badge such as `Lean trust: C3/T`; include the commit, headline theorem scope and replay status in its linked report. Never infer a boundary or display a passing badge solely from an audit process exit code.

## Limits

This audit trusts existing `.olean` files unless replay is requested, and never compares them with current sources. It checks built theorems, not all definitions or unbuilt proof targets. The generated-lemma name filter is heuristic. Literal Lake roots are supported; computed roots, globs, custom build layouts and external module paths may need explicit options.

Source scanning ignores nested comments and string literals but remains lexical. Kernel bypass detection is conservative: standalone file options mark the module, scoped theorem names mark their dependency cones, and unrecognized scoped commands mark their module. Same-suffix declaration names can overapproximate a scoped bypass. Macro-generated options and bypasses in dependency sources can evade detection. Missing source mappings are reported. Native execution analysis is a static approximation of code dependencies; dynamically generated code, opaque foreign code, and unusual compiler transformations require review. Replay cannot validate intended axioms, native evaluation, semantic vacuity, model fidelity, translator correctness, or the top-level specification.

The tool does not choose M/T/A, prove replacement equality, establish hardware equivalence, or certify a whole repository from a few headline results. Public outputs include theorem names and lexical findings; diagnostic logs can include local paths, so review them before sharing.

## Development and citation

```sh
python -m unittest discover -s tests -v
```

The test suite uses an installed Lean 4.36 toolchain, builds tiny fixtures offline without Mathlib, and exercises both replay backends. See [CONTRIBUTING.md](CONTRIBUTING.md) and [CHANGELOG.md](CHANGELOG.md).

How to cite:

```bibtex
@misc{mahmud2026leanhwtrust,
  title  = {How Much Can You Trust a Lean 4 Hardware Proof? Trust Boundaries, Ecosystem Audit, and Certificate-Checking Costs},
  author = {Yasir Mahmud},
  year   = {2026},
  url    = {https://github.com/yasirmahmud/lean-hw-trust},
  note   = {lean-trust-audit version 0.1.0}
}
```
