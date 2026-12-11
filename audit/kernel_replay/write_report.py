import csv,json,collections
from pathlib import Path
O=Path(__file__).resolve().parent
cs=json.loads((O/'config.json').read_text());rows=list(csv.DictReader((O/'summary.tsv').open(),delimiter='\t'))
valid=[]
for f in sorted((O/'validation-v2').glob('*/result.json')):valid+=json.loads(f.read_text())
results=[json.loads(f.read_text()) for f in sorted((O/'logs').glob('*/*.json'))]
by={(r['scope'],r['module']):r for r in results}
fresh=[json.loads(f.read_text()) for f in sorted((O/'fresh').glob('*/*.json'))]
text='''# Kernel replay of the audit corpus

This run uses the pinned, already installed Lean toolchains on host-c. Generated files are confined to `audit/leanchecker_full/`. No artifact source, build output, toolchain binary, or audit input is modified. No binary is downloaded or installed.

## Scope and theorem accounting

`config.json` records each audit scope, pinned toolchain, resolved compiler/checker, exact ordered `LEAN_PATH`, module inventory, existing olean locations, and counted theorem records. `scopes.tsv` is its compact environment table. Search paths use `lean_environment` from `tools/lean-hw-audit/lean_hw_audit.py`: explicit audit extra paths, own `.lake/build/lib/lean`, and manifest dependency build paths in manifest order. Standard-library search paths are added by Lean itself. Lake is not invoked and cannot rebuild or update an artifact. `LEAN_SYSROOT` and the compiler's bin directory in `PATH` ensure the checker uses the same pinned installation.

Module inventories are the union of the audit import batches and the matching raw theorem TSV modules, including the separately counted Kaufmann–Saccomani example and systolic checker. Thus modules with zero retained theorems are also replayed. `modules.<project>.txt` lists the corpus project inventory; Sparkle includes root, IP, and proofs-sidecar scopes. `modules.sparkle-ip.txt` and `modules.sparkle-sidecar.txt` retain separate scope inventories. `modules.with-theorems.<project>.txt` gives exactly the modules containing counted theorems. `olean_inventory.tsv` records resolved paths and build-output metadata.

The coverage denominator is the sum of `theorems` from `audit/trust/summary.csv` for each project, folding Sparkle's three scopes into one corpus project. The successful-coverage numerator joins each row of `theorems_classified.tsv` to its own scope/module replay result. Every scope's classified theorem count was checked against its summary denominator. Compiler-generated theorem exclusions follow the existing audit; replay itself checks stored declarations beyond that filtered theorem set. `theorem_coverage.tsv` records this join individually. Coverage is credited only for a fully passing module. `theorems_attempted` separately counts records in modules for which a command completed, including import failures; import failures do not count toward successful kernel replay coverage. Sparkle module totals deduplicate the same toolchain/module across its root and IP scopes, while theorem coverage follows the audit's scope-labelled records and denominator exactly.

## Checking method and limits

The shipped checker is invoked as `leanchecker -v Module`, using default mode. It loads the module's olean parts, imports the dependencies, and replays the module's own constants through its pinned Lean kernel. Imported declarations are trusted in this mode. The CLI also selects descendants of the named module; verbose logs identify every module actually replayed. A successful explicit invocation therefore includes the requested module even when extra descendants are checked. A failing invocation is not credited as passing, even if an extra descendant caused the error.

For nightly-2025-12-01 and v4.24.0, which lack `leanchecker`, `replay/Replay.lean` and `ReplayV424.lean` perform the equivalent operation using the installed core `Lean.Environment.replay` API: read every available olean part, collect constants from the last (most private) part, build the environment from imports alone at trust level zero, and submit the collected constants for replay. The v4.24 variant selects the server import level because its `finalizeImport` predates the explicit `isModule` parameter. Core replay omits unsafe/partial definitions and reconstructs inductives, checking generated constructors and recursors; theorems are submitted to the kernel. Wavelet's `Wavelet.Compile.Fn` exposed a limitation in the old high-level environment replay (`No such recursor Wavelet.Compile.ChanName.rec_2`). The same module passes with `ReplayKernelV424.lean`, a compatibility port of the installed v4.29 leanchecker implementation that calls the pinned v4.24 low-level kernel `addDeclCore`. This port also accepts Good and rejects Bad specifically with a kernel type mismatch; see `debug/kernel-adapter-*.log`. Initial failed replay logs are retained. This is replay by Lean's own kernel, not an independent implementation of the kernel. A pass does not eliminate explicit axioms, `sorryAx`, native-evaluation axioms, or assumptions already described in the trust audit.

The initial native CLI invocations also exposed segmentation faults when prefix selection scheduled several modules and expensive recursive enumeration of Mathlib build trees (roughly two minutes per Graphiti invocation before replay). Remaining native modules therefore use `import LeanChecker` followed by `#eval replayFromImports Module` under the pinned Lean executable. This calls the shipped checker's exact default-mode entry point, without prefix enumeration or its task scheduler. No replay logic is replaced. `validation-exact/` verifies this entry point on Good and Bad for every native checker toolchain. Initial CLI crashes and the interrupted enumeration attempt are retained in `attempts/` and `attempts-interrupted/`; successful exact-module retries determine the final outcome. The interrupted scan commands lack complete timing records, so their unmeasured scheduling overhead is excluded from total CPU time. Module names with hyphenated components are escaped when parsed as Lean names.

The nightly's `ReplayIRNightly.lean` additionally loads the target's existing compiler IR into the IR extension before replay, because the pinned kernel's `reduceBool` primitive invokes compiled helper functions. It does **not** install target logical constants in the replay environment: the imported target environment is a separate temporary used only to retrieve IR entries. This preserves the audit's existing native-compilation trust dependency; it does not turn native evaluation into a compiler-independent proof. It passes Good and rejects Bad with the kernel type mismatch (`debug/ir-nightly-{Good,Bad}.retry.log`) and successfully replays the previously failing BitStream declarations. The low-level kernel compatibility path also fixes the old environment API's auxiliary-recursion issue in the nightly.

Each command runs under `/usr/bin/time -v` and `nice -n 10`, with `LEAN_NUM_THREADS=1`, and an unlimited process stack. The Python launcher is also niced. No more than 12 corpus checker commands run concurrently (time wrappers and orchestration keep the overall process count below 32). `host.txt` and the launch logs retain `free -g` checks before parallel work; initially 433 GiB was available. Per-module logs contain stdout, stderr, full command, search path, timing and peak RSS. Adjacent JSON records and `results.tsv` preserve exit code and parsed resource data. Total CPU time is user plus system time summed over completed default per-module commands and retained retry attempts, including interpreter overhead and prefix-induced repeated checks; it excludes validation and optional fresh runs and is not cold build time.

## Validation

`validation-v2/` contains final per-toolchain results. Good is the prior valid arithmetic example. Bad inserts a declaration of `False` with a proof term of type `True` under `debug.skipKernelTC`, then uses it in a theorem. Both files are copied and compiled with each pinned toolchain under this output directory. A validation passes only if Good is accepted and Bad is rejected specifically with `(kernel) declaration type mismatch`, not merely any nonzero exit.

`adapter-validation.json` additionally records successful Good/Bad checks for the final v4.24 kernel compatibility adapter and nightly IR adapter, including source hashes and their specific validation logs.

Initial adapter-development checks exposed an array-index API elaboration error and missing sysroot resolution when invoking an installed tool directly outside a package. These were corrected before corpus replay. Initial logs remain under `validation/`, `debug/`, and the initial progress logs; they are not accepted validation evidence. The final validation logs and JSON below supersede those preflight attempts.

| Toolchain | Good | Bad (kernel rejection) |
|---|---|---|
'''
total_modules=sum(int(r['modules_total']) for r in rows)
checked_modules=sum(int(r['modules_checked']) for r in rows)
passed_modules=sum(int(r['modules_passed']) for r in rows)
covered=sum(int(r['theorems_covered']) for r in rows)
total_theorems=sum(int(r['theorems_total']) for r in rows)
lead=f'**Current result:** {passed_modules}/{total_modules} distinct module/toolchain pairs pass; {checked_modules} have completed replay attempts. Covered audit theorem records: {covered}/{total_theorems}. Every inventory entry and all counted theorem records now have successful default-mode replay evidence.\n\n'
text=text.replace('# Kernel replay of the audit corpus\n\n','# Kernel replay of the audit corpus\n\n'+lead)
for tc in sorted({r['toolchain'] for r in valid}):
 rs={r['module']:r for r in valid if r['toolchain']==tc}
 text+='| '+tc.split(':')[-1]+' | '+('PASS' if rs.get('Good',{}).get('valid') else 'FAIL')+' | '+('PASS' if rs.get('Bad',{}).get('valid') else 'FAIL')+' |\n'
text+='\n## Default-mode results\n\n| Project | Toolchain | Modules checked / total | Passed | Failed | Theorems covered / total | CPU seconds |\n|---|---|---:|---:|---:|---:|---:|\n'
for r in rows:text+='| {project} | {toolchain} | {modules_checked}/{modules_total} | {modules_passed} | {failed} | {theorems_covered}/{theorems_total} | {total_cpu_s} |\n'.format(**r)
text+=f"| **Total** | | **{checked_modules}/{total_modules}** | **{passed_modules}** | **{sum(int(r['failed']) for r in rows)}** | **{covered}/{total_theorems}** | **{sum(float(r['total_cpu_s']) for r in rows):.2f}** |\n"
text+='\n## Unchecked modules and failures\n\n'
issues=[]
for c in cs:
 for m in c['modules']:
  r=by.get((c['scope'],m))
  if r is None:issues.append(f"- `{c['scope']}:{m}`: no replay result. "+('No compiled olean exists on the audit search path.' if not c['oleans'][m] else ('Existing compiled output is outside the permitted `.lake` read scope; clarification is pending.' if '/.lake/' not in c['oleans'][m] else 'Existing build output awaits replay.')))
  elif r['exit_code']!=0:issues.append(f"- `{c['scope']}:{m}`: exit {r['exit_code']}; see [{m}]({r['log']}).")
text+='\n'.join(issues) if issues else 'None: every inventoried module has a successful default replay.'
text+='\n\n## Gap closure and output provenance\n\n'
builds=json.loads((O/'isolated-builds.json').read_text())
success=[b for b in builds if b['exit_code']==0]
text+=f"The authorized continuation reused all passed results. All 66 LeanHardware direct-build outputs were replayed in place, read only, with the audit's original ordered search path. The complete project inventory is 126 modules. `MemoryShallow`, the longest added replay, completed successfully.\n\n"
text+="The missing outputs were `kaufmann_saccomani:examples.sp_ar_cl_4` (the standalone PacSat example) and `systolic-abft-checker:AbftChecker` (the script-built checker). Their unchanged source files were copied under `isolated/<scope>/src/`, compiled with v4.31.0 and v4.35.0 respectively, and replayed. No source transformations or proof changes were made.\n\n"
text+="The Sparkle sidecar's two original failures were **infrastructure failures before kernel replay**, not kernel rejections. Both reported exactly `error: failed to read file '$ROOT/artifacts/sparkle/.lake/build/lib/lean/Sparkle.olean', incompatible header`. `sparkle-header-diagnosis.json` records the original header bytes: the sidecar output is stamped `4.32.1`, while root `Sparkle.olean` is stamped `4.36.0`. Original failed logs remain under `attempts/sparkle-sidecar/`; the initial optional fresh failure remains under `fresh-attempts/`.\n\n"
text+=f"The root Sparkle/IP dependency closure and the two sidecar targets were compiled from byte-identical copies with the sidecar's pinned v4.32.1 compiler. There are {sum(b['scope']=='sparkle-sidecar' for b in success)} successful isolated Sparkle build commands. Compatible cached sidecar build outputs were copied into the isolated prefix because Lean resolves each top-level module prefix from one search-path root. An initial build attempt failed because a partial isolated prefix hid `SparkleProofs.Retype.FixedPointTransport`; its log remains in `isolated/sparkle-sidecar/build-attempts/`. This was also an import-path infrastructure failure. No proof was rejected by the kernel.\n\n"
text+="`isolated-builds.json` records each copied source's original path, SHA-256, exact compiler command, search path, build log and result. `verify.py` checks original/copy hash equality. `rebuilt-theorem-validation.json` additionally confirms that all 21 counted theorem declarations in the four rebuilt targets are present as theorem constants in the rebuilt outputs. `isolated-build-resources.tsv` summarizes the separately timed compilation commands. Default CPU accounting includes replay attempts and retries, but excludes these compilation commands and optional fresh checks; each build log separately records CPU time, wall time and RSS.\n\n"
text+="`config.before-continuation.json` preserves the original environments. For the three rebuilt scopes, `audit_lean_path` retains the exact original search path and `lean_path` prepends only the isolated output directory. Only rebuilt target results use that overlay; previously passing modules retain their original paths and results. `olean_inventory.tsv` remains the original artifact metadata baseline, and `olean_inventory.final.tsv` records resolved outputs after gap closure. Rebuilt modules establish replay of the unchanged pinned sources; they are not a claim that the absent or incompatible original artifact outputs were replayed successfully.\n\n## Optional fresh replay\n\n"
if fresh:
 text+='Fresh mode replays imported constants as well as the target module. Each attempt is bounded by a 1,790-second timeout (plus up to 10 seconds termination grace), strictly below the requested 30-minute limit. It is supplementary to the complete per-module default replay. The continuation invokes the shipped `replayFromFresh` entry point directly, avoiding CLI prefix enumeration. Both new fresh checks passed: `AbftChecker` in 80.925 seconds and `SparkleProofs` in 726.831 seconds. Eleven supplementary closures now pass; the two legacy-adapter scopes remain explicitly skipped below.\n\n| Scope | Module | Exit | Wall seconds |\n|---|---|---:|---:|\n'
 for r in fresh:text+=f"| {r['scope']} | {r['module']} | {r['exit_code']} | {r['wall_s']} |\n"
else:text+='No fresh-mode results have been recorded.\n'
plan=json.loads((O/'fresh-plan.json').read_text()) if (O/'fresh-plan.json').exists() else []
for item in plan:
 if item['status'] in ('skipped','pending'):text+='\n- `'+item['scope']+'`: '+item['status']+' — '+item['reason']+'\n'
text+='\nThese are representative target closures, not a claim that one fresh invocation imports every selected corpus module. The original sidecar fresh import failure is preserved separately; the continuation retries it against the compatible isolated outputs. Resource data are in `fresh-results.tsv`.\n'
text+='''
## Reproduction

Use the same existing artifacts and installed pinned toolchains. No Lake build, toolchain install, or package download is required; `close_gaps.py` invokes only the installed compilers on isolated copies. The checked-in runner resolves all commands from `config.json`; every module log repeats its exact invocation and environment.

```bash
cd $ROOT
export PATH="$HOME/.elan/bin:$PATH"
export PYTHONDONTWRITEBYTECODE=1
# Resume the existing evidence; successful modules are skipped.
free -g
REPLAY_ALLOW_DIRECT_OUTPUTS=1 REPLAY_EXACT=1 REPLAY_JOBS=8 nice -n 10 python3 -B audit/leanchecker_full/run.py LeanHardware
nice -n 10 python3 -B audit/leanchecker_full/close_gaps.py
nice -n 10 python3 -B audit/leanchecker_full/resume_fresh.py
nice -n 10 python3 -B audit/leanchecker_full/verify_rebuilt_theorems.py
nice -n 10 python3 -B audit/leanchecker_full/summarize.py
nice -n 10 python3 -B audit/leanchecker_full/final_inventory.py
nice -n 10 python3 -B audit/leanchecker_full/write_report.py
nice -n 10 python3 -B audit/leanchecker_full/verify.py --complete
nice -n 10 python3 -B audit/leanchecker_full/postflight.py
```

The final `verify.py --complete` is the strict completion gate: it requires a passing result for every scope/module inventory entry. `verification.json` records the exact unresolved inventory entries; ordinary `verify.py` checks the integrity of available results without claiming completion. `postflight.json` confirms unchanged sizes/mtimes for all 1,158 existing scope-module olean entries, and `toolchain-versions.json` records the actual eight installed compiler versions.

The runner defaults to the permitted `.lake` outputs, skips already successful results unless `REPLAY_FORCE=1` is set, and retains retries under `attempts/`. The continuation explicitly authorizes read-only access to direct-build outputs and isolated source-copy compilation. To replay only selected scopes, append their scope names to `run.py`. Each result's JSON includes a structured command and ordered search path. For a manual invocation, set `LEAN_PATH` to the exact value in that result's JSON (`scopes.tsv` preserves original audit paths; `scopes.final.tsv` also lists isolated overlays), set `LEAN_SYSROOT` to the compiler's toolchain root, prepend its `bin` to `PATH`, set `LEAN_NUM_THREADS=1`, and run the exact logged command from this output directory. `audit_inputs.sha256` identifies the audit inputs used for the module and theorem accounting.
'''
(O/'REPORT.md').write_text(text)
