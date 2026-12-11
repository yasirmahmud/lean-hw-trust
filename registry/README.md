# Lean 4 Hardware Works Registry

A living registry of public Lean 4 developments in digital hardware: circuit arithmetic, RTL/HDLs, compiler representations, ISA/memory semantics, and hardware security. The initial 32 works come from the paper's reviewed `taxonomy.csv`; review cutoff **2026-12-07**. This is a targeted landscape survey, with English-language and public-artifact coverage limits.

Include a distinct development with substantial implemented semantics, reusable proofs, or a paper/preprint describing such a result. Merge a paper, preprint, and repository for the same development. Plans without implementations, Lean 3 projects, and general software verification without a hardware result are outside this scope. Later contributions may extend the date coverage with explicit evidence.

`works.csv` preserves the public taxonomy fields, adds `profile`, and retains the existing `audited` field. No private notes are included. `verifiedurl` is the primary classification source; repository snapshots are pinned where available. `evidence_for_classification` states the claim's scope. `llm_assisted=no` means no affirmative documentation found, not evidence of absence. `audited=yes` identifies one of the paper's 12 audit subjects, not an endorsement or a statement that every result was replayed.

A profile is **C/B**: checking class / hardware boundary. C0 admits sorry, proposition/arbitrary-Sort axioms, or kernel bypass; C1 trusts an unproved project native replacement; C2 adds compiler/runtime trust (including Lean core-library native implementations); C3 is kernel-only. M concerns a Lean model, T includes an unverified translator/emitter, and A concerns artifact bytes. A range such as `C2-C3/M` covers selected headline results. `--/T (model)` means the paper gives a model boundary without a finished headline proof profile. Empty cells mean the paper does not assign a profile; they must not be inferred from the broader `trust_surface` label.

Profiles describe the paper's selected headline claims, not every theorem in a repository. Historical uncertainty notes are superseded by the reviewed CSV and paper profile tables. New profile claims require theorem-level justification. The `trust_surface` column is the paper's older descriptive grouping and remains for compatibility.

Run `python scripts/validate.py` before proposing a change. See [CONTRIBUTING.md](CONTRIBUTING.md).

Data: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Attribute the registry and paper, link the license, and identify changes:

```bibtex
@misc{mahmud2026leanhwtrust,
  title  = {How Much Can You Trust a Lean 4 Hardware Proof? Trust Boundaries, Ecosystem Audit, and Certificate-Checking Costs},
  author = {Yasir Mahmud},
  year   = {2026},
  url    = {https://github.com/yasirmahmud/lean-hw-trust},
  note   = {Lean 4 Hardware Works Registry (initial snapshot: 2026-12-07)}
}
```
