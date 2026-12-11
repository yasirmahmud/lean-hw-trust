# Taxonomy and bibliography verification notes

Review cutoff: **2026-12-07**. Scope: `DECISIONS.md` A3, public 2023–2026 Lean 4 hardware semantics, circuits, compiler representations, ISAs/memory, or hardware security. The survey unit is a distinct research development. A paper, preprint and its repository normally occupy one row. The 12 audited identities are all represented exactly once.

## Method and evidence

The seed was treated only as a discovery list. Title and author metadata were taken from fetched arXiv abstract pages, Springer/Cambridge/IEICE/TU Wien publisher records, DBLP records, official ACM SIGPLAN publication programs, or GitHub READMEs. The EPFL publisher/lab benchmark page verifies the IWLS 2015 citation; its lab-hosted primary PDF supplies the exact title and authors, and the pinned benchmark README independently confirms the publication context. Unknown fields were omitted. Official ACM SIGPLAN programs are publisher-owned primary sources; they supply the limited entries for the width-independent paper, compositional MSI and Kami where article endpoints blocked access. No search snippet alone supports a bibliography entry.

`verification_sources/` retains retrieved text/metadata, source URLs, HTTP status and response hashes for direct requests, plus successful web-tool transcripts. Failed fetches and unrelated responses remain as an attempt log and are **not** verification evidence. `bibliography_provenance.json` maps citation keys to records; paths beginning `../` refer to read-only context elsewhere in this repository. Files without that prefix are under `verification_sources/`. `verify_fetch.py` and `pin_sources.py` perform read-only retrieval; `build_literature.py` generates the bibliography and CSV from the reviewed records without network requests. No content fetched from the web was executed as instructions.

For audited projects, READMEs are pinned to the exact audit commits in `audit/build_log.csv`; GitHub commit endpoints were independently fetched to confirm identities and years. Additional repository citations are pinned through fetched GitHub commit metadata. Repository years denote the **consulted snapshot**, not a claim of first publication. The FloatSpec README describes v4.29.0, but its pinned `lean-toolchain` says v4.34.0-rc2; the CSV uses the actual toolchain file. Missing toolchains remain blank.

Titles and author lists preserve the selected primary source, including capitalization and author order. BibTeX name inversion and TeX escaping preserve the same names. Two publisher metadata defects were normalized: literal `\\xa0` sequences to spaces, and TU Wien's UTF-8 text decoded as Latin-1 for “Pastèque”. The EPFL PDF's combining accent was normalized to Unicode NFC: **Amarú**, rather than the seed's Amarù. Print year 2024 is used for the expanded Pacheck journal paper (online 2022). Lean4Lean uses the fetched abstract page's current title, not an older search-index title.

Repository READMEs often supply no author list. `author` is omitted for those records. Owner-derived prefixes (`lambdaclass`, `nathsou`, `satnam`, `leanprover`, `opencompl`, `amarelyy`, `succinctlabs`, `beneficialaifoundation`, `salinhkuhn`, `arminbiere`, `yosyshq`, `lsils`) are stable **key namespaces**, not assertions of authorship. This is an explicit exception to the first-author key convention necessitated by the no-fabrication rule. Obtain an author-preferred citation before publication if these records need named attribution. Sparkle's README explicitly names Junji Hashimoto.

## Classification conventions

The single trust label describes the selected headline theorem and its connection to the represented artifact. It is not a census of theorem tactics or a statement that every file in a project shares that label. Lean's standard axioms are permitted by `kernel-only`; `sorry`, project axioms and unverified native evaluation are not. Native evaluation of a checker with a proved soundness theorem belongs to `verified-checker`, as requested. The trust-surface cell classifies the selected headline claim. Compiler-framework preservation over its own IR semantics is `kernel-only`; deployment through unverified import/export is recorded separately in RQ2. A headline claim about an externally written artifact imported through an unverified tool is `unverified-frontend`. Round-trip tests and external equivalence checks are valuable evidence, but do not by themselves prove the Lean importer correct.

`llm_assisted=yes` records a documented agent/proof-generation or hardware-exploration workflow, or an explicit AI-use statement. **`no` means no affirmative documentation found in the consulted source**, not proof that no AI was used. This is a limitation of the required binary field. LambdaHDL documents model-proposed exploration configurations; PTX and Salt explicitly disclose proof/model assistance. Merely targeting LLM-friendly hardware descriptions does not establish assistance, so ARCH remains `no` pending a development statement.

`audited=yes` is an identity badge from the specified audit set. It does not mean that this task rebuilt the repository or endorsed all results. The taxonomy reuses the existing read-only build and trust audit records.

## Important uncertainties for human review

- **Graphiti:** the pinned core source declares `AssocList.bijectivePortRenaming_inverse` as an axiom. The selected label is `native-eval-axiomatic`, conservatively reflecting this core boundary. The current audit does not by itself establish a dependency from every ASPLOS headline theorem to that axiom. Trace the precise published theorem before using the cell as a claim about the ASPLOS result. WIP NoC/liveness admissions must not be attributed wholesale to that paper.
- **LNSym:** `Correctness/Iterate.lean` uses `@[implemented_by iterate_impl]`. The existing audit reports native execution through this project implementation in 11 documented theorems. This motivates `native-eval-axiomatic`; many other results are kernel-only or use a verified bitvector checker. Trace the exact routines cited in the paper before generalizing.
- **Sparkle:** `kernel-only` is specifically the README's supported source-to-IR proof-producing path. The pinned broad build also has seven admitted documented theorems and native evaluation; some ISA examples acknowledge admissions. The label does not certify arbitrary Signal programs, all ISA proofs, optimizers, emitted SystemVerilog, or physical hardware.
- **ruby-lean:** the parametric sorting proofs justify `kernel-only`. The audit finds two checker-based auxiliary results; the entire repository is not exclusively kernel-only.
- **Lean-MLIR:** the label concerns importing external MLIR into the Lean SSA encoding. Native Lean rewrite metatheorems can be kernel-only. The repository also contains unrelated WIP experiments, custom axioms and native evaluation; those are not all attributed to the ITP 2024 result.
- **Wavelet:** `kernel-only` is scoped to the paper's two core passes formalized in Lean. The Rust frontend, elaboration/typechecker interface, emitted circuits and whole compilation flow are broader trust boundaries. A classification of the entire Rust-to-hardware pipeline would instead emphasize the frontend.
- **LeanHardware:** the deterministic Verilog-to-Lean importer is the selected dominant boundary. The audit also finds extensive native evaluation. Classification as frontend-trusting must not conceal this second boundary.
- **ARCH:** both HDL/IR rendering and reflective `bv_decide` matter. The row selects the unverified rendering boundary connecting the Lean proof to emitted RTL. The paper's external miter checks improve confidence but are not a Lean proof of that renderer.
- **CktFormalizer:** the abstract's source-level “kernel-accepted” equivalence evaluation motivates the selected provisional `kernel-only` cell. This is **not a tactic/axiom audit**; inspect the released proof targets for `bv_decide`, native evaluation and inherited Sparkle admissions before claiming an exclusively kernel-only trust base. Proof-producing source results and simulated RTL results are distinct evaluations.
- **SP1/Jolt:** imported Sail semantics are a frontend boundary even when chip/expansion proofs are axiom-clean. SP1's README distinguishes soundness results, deferred completeness obligations and native conformance tests. Neither row asserts an end-to-end zkVM soundness proof.
- **FloatLib/FloatSpec:** included at the arithmetic edge because they formalize encoded IEEE-style operations and rounding used in datapaths. They do not claim a verified RTL implementation. FloatLib's opt-in unchecked native-FPU path is outside its certified-backend row. FloatSpec's claimed absence of placeholders is not a semantic correspondence audit of the Flocq port.
- **PacSat:** classifier is the reflective PAC/LRAT certification path, not a count of how many library lemmas need native evaluation. The public artifact is dated November 2026; TACAS 2027 acceptance is unverified.
- **Salt:** the kernel-only label concerns its Lean architectural proof link. The separately SAT-checked silicon boundary must remain visible in prose; this is not a kernel-only proof of a manufactured chip.
- **Unaudited rows:** labels summarize public descriptions and targeted source inspection, not fresh builds or `#print axioms` audits. Particularly review CktFormalizer, floating-point libraries, the width-independent tactic and the exact theorem selected for each coherence paper.

## Inclusion decisions

All included works satisfy the date window as a paper/preprint date or a dated public repository snapshot. A repository README must describe substantial semantics or a reusable proof development; a plan alone is insufficient. The table below records the substantive reason for each inclusion. Bibliography-only tools and classics are not added to the taxonomy merely to fill cells.

| Key | Work | Inclusion reason |
|---|---|---|
| `amarelyy2026systolic` | systolic-abft-checker | Encoded arithmetic, circuit certificates, or bitvector semantics used in hardware proofs. |
| `beneficialaifoundation2026floatspec` | FloatSpec | Encoded arithmetic, circuit certificates, or bitvector semantics used in hardware proofs. |
| `bhat2024peephole` | Lean-MLIR | Verified hardware-relevant compiler passes or IR transformations. |
| `bhat2025width` | Width-independent bitvectors | Encoded arithmetic, circuit certificates, or bitvector semantics used in hardware proofs. |
| `biswas2026jolt` | Jolt-QED | Hardware masking or zkVM circuit/ISA correspondence. |
| `boving2025bitvector` | bv_decide/LeanSAT | Encoded arithmetic, circuit certificates, or bitvector semantics used in hardware proofs. |
| `camaioni2026composable` | Composable MSI coherence | ISA semantics, architectural proofs, or coherence/memory semantics. |
| `cao2026qimeng` | QiMeng-TheoremV | Substantial HDL/circuit semantics and verification targets. |
| `fang2026leanhardware` | LeanHardware/LeanRTL | Substantial HDL/circuit semantics and verification targets. |
| `george2026floatlib` | FloatLib | Encoded arithmetic, circuit certificates, or bitvector semantics used in hardware proofs. |
| `hashimoto2026sparkle` | Sparkle | Substantial HDL/circuit semantics and verification targets. |
| `herklotz2026graphiti` | Graphiti | Verified hardware-relevant compiler passes or IR transformations. |
| `hickey2026authority` | Salt application-to-silicon | ISA semantics, architectural proofs, or coherence/memory semantics. |
| `iskander2026barrett` | Barrett one-bit barrier | Hardware masking or zkVM circuit/ISA correspondence. |
| `iskander2026fresh` | Fresh masking composition | Hardware masking or zkVM circuit/ISA correspondence. |
| `iskander2026prime` | Prime-Field PINI | Hardware masking or zkVM circuit/ISA correspondence. |
| `iskander2026ring` | PQC ring foundations | Hardware masking or zkVM circuit/ISA correspondence. |
| `kaufmann2026composing` | Kaufmann–Saccomani PacSat | Encoded arithmetic, circuit certificates, or bitvector semantics used in hardware proofs. |
| `koska2026ptx` | Formalizing PTX | ISA semantics, architectural proofs, or coherence/memory semantics. |
| `lambdaclass2026lambda` | LambdaHDL | Substantial HDL/circuit semantics and verification targets. |
| `leanprover2026lnsym` | LNSym | ISA semantics, architectural proofs, or coherence/memory semantics. |
| `lin2026flow` | Wavelet | Verified hardware-relevant compiler passes or IR transformations. |
| `lyu2026rtl` | Rtl2lean | Substantial HDL/circuit semantics and verification targets. |
| `nathsou2026hdlean` | HDLean | Substantial HDL/circuit semantics and verification targets. |
| `opencompl2026riscv` | sail-riscv-lean | ISA semantics, architectural proofs, or coherence/memory semantics. |
| `salinhkuhn2026selection` | Verified RISC-V instruction selection | Verified hardware-relevant compiler passes or IR transformations. |
| `satnam2026ruby` | ruby-lean | Substantial HDL/circuit semantics and verification targets. |
| `succinctlabs2026spone` | SP1/Clean | Hardware masking or zkVM circuit/ISA correspondence. |
| `xiong2026cktformalizer` | CktFormalizer/CktLean | Substantial HDL/circuit semantics and verification targets. |
| `yang2026circuitprover` | CircuitProver | Substantial HDL/circuit semantics and verification targets. |
| `zhang2026coherence` | Heterogeneous coherence | ISA semantics, architectural proofs, or coherence/memory semantics. |
| `zhao2026floating` | ARCH HDL floating point | Encoded arithmetic, circuit certificates, or bitvector semantics used in hardware proofs. |

## Exclusions and merged records

| Candidate | Decision and reason | Evidence |
|---|---|---|
| `verified-hardware-synthesis` | Excluded: plan without implemented semantics/proofs. | Fetched README: “Status: idea and research plan. No code yet.” (`verification_sources/synthesis_plan.json`). |
| Bingen's 2023 circuit-verification thesis | Excluded: Lean 3, explicitly outside A3. | Fetched Leiden thesis PDF, title page and abstract (`verification_sources/bingen.json`). No guessed thesis bibliography was added. |
| RISC Zero Lean model | Unverified/excluded pending retrievable primary README and dated contribution. | See `lit_unverified.md`; direct GitHub fetches returned 404 despite Reservoir/search-index records. |
| xv6iris / MachCSL | Excluded from the core grid: headline results verify OS/software binaries; not counted again as Sail hardware-model work. Boundary-sensitive exclusion. | Fetched arXiv 2609.04043 abstract and canonical Lean README (`xv6.json`, `xv6_repo.json`). A broader ISA-client taxonomy could include it, but should state that extension. |
| `ship-your-interpreter` | Excluded: proves interpreter-binary/software-semantics correspondence using an existing ISA model. | Fetched canonical BasisResearch README (`ship.json`); the seed's owner alias is not treated as a separate work. |
| SafeJIT | Excluded: application/JIT memory-safety result over existing Sail models, rather than a new hardware-verification development. | Fetched arXiv 2611.28436 abstract (`safejit.json`). Its reported Sail frontend issue can be discussed separately with the actual source. |
| Analog RC-filter formalization | Excluded from this five-layer digital-hardware grid: analog impedance/circuit-theory proof of concept; no honest matching layer. | Fetched arXiv 2611.31159 abstract (`analog.json`). This is a scope choice, not a claim that it is invalid or merely fabricated. |
| K-CIRCT; FIRRTL width inference | Excluded: K/Rocq developments, respectively, rather than Lean 4. | Fetched arXiv 2404.18756 and 2601.12813 records (`kcirct.json`, `firrtl.json`). |
| Kami; Kôika; ACL2/HOL classics | Background bibliography only: other proof assistants and/or before 2023. | Verified primary records in `refs.bib`. |
| Lean 4, Mathlib, Lean4Lean, CaDiCaL, Kissat, LRAT, cake_lpr, drat-trim, Pacheck, AMulet2, TalisMan2, Certifaiger, ABC, EPFL, AOKI, Yosys, Sail | Background/tools only; not separate eligible Lean 4 hardware developments in the date window. | Verified primary records in `refs.bib`. The Mathlib CPP 2020 paper is background for Mathlib, not evidence that Mathlib4 existed in 2020. |
| LRAT-Catcher | Background candidate excluded from grid: fetched abstract demonstrates generic SAT-certificate importing and combinatorial applications, without a specific hardware semantics/circuit result. | arXiv 2607.00815, fetched (`lratcatcher.json`). |
| Sparkle / HDL components; CktLean; LeanRTL; Graphiti paper/repo; Wavelet paper/repo; Lean-MLIR paper/repo; PacSat paper/artifact; SP1 Clean package/repo | Merged into one row per development. | Linked primary sources and pinned audit identities. Distinct width-independent reasoning and instruction-selection developments are retained even though their code is upstreamed into Lean-MLIR. |
| TalisMan2 IJCAR tool and PacSat use of it | The non-Lean algebraic tool is bibliography-only; the later Lean certificate composition is an included distinct development. | Verified IJCAR 2026 publisher paper and November 2026 Lean preprint/artifact. No claim that TalisMan2 itself was implemented in Lean. |

## Search coverage and limitations

Discovery used arXiv abstract pages and the fetched arXiv search `"Lean 4" hardware` (ordered by announcement date); DBLP title searches and records; web queries in the style of Google Scholar; GitHub README/project searches; and Reservoir. Representative executed query families paired Lean 4 with hardware/RTL/Verilog/FPGA/Chisel/CIRCT, processors/ISA/RISC-V/Arm/memory models/cache coherence, multipliers/floating point/systolic/accelerators, and LRAT/verified SAT/bitvectors. Named searches covered MLIR, masking, Jolt and the full background-tool list. The query log is in `literature_search_log.md`.

This is a targeted, reproducible bibliography audit, **not an exhaustive systematic review**. Discovery favors English-language indexed papers and documented public Lean repositories. A repository being public or compiling does not establish its proof claims. Undocumented AI use and inaccessible artifacts remain unknown. The requested 30–40 range is an aim, not an inclusion criterion. Empty grid cells are left empty.

## Counts

**32 included works; 57 bibliography entries; 12 audited identities; 4 unresolved items/source claims.** The extra bibliography entries are tools, background or independently citable artifacts.

| Hardware layer | kernel-only | verified-checker | unverified-frontend | native-eval-axiomatic | Total |
|---|---:|---:|---:|---:|---:|
| gate-arith | 3 | 3 | 1 | 0 | 7 |
| rtl-hdl | 5 | 0 | 4 | 0 | 9 |
| compiler-ir | 2 | 0 | 1 | 1 | 4 |
| isa-memory | 4 | 0 | 1 | 1 | 6 |
| security-zk | 4 | 0 | 2 | 0 | 6 |
| Total | 18 | 3 | 9 | 2 | 32 |

Kinds: paper 6, preprint 16, repo 10. LLM-assisted documentation found: 8.


## Review 1 reconciliation (2026-12-10)

Lean-MLIR moves from unverified-frontend to kernel-only: its selected headline preservation theorem is about its own IR semantics, as for Graphiti. All other rows were checked against the same headline-claim rule and retained. Current generated totals are 20 kernel-only, 4 verified-checker, 8 unverified-frontend; disclosed LLM workflows occur in 4/20 and 4/8 of the first and last groups. Earlier uncertainty notes/counts above record prior stages and are superseded by this reconciliation and taxonomy.csv.
