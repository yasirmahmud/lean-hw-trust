# Changelog

## 0.1.0

Initial open-source release candidate: extracted the research audit engine for arbitrary built Lake projects; added C0–C3 trust profiles, type-aware axiom analysis, native replacement reporting and proved-override assertions, replay with runtime self-test and bundled adapter, five-line Markdown/LaTeX statements, configurable CI policy, and offline unittest fixtures. Preserves descriptive research categories and the legacy console alias.

Review 2 validation: all twelve audited projects and exceptional scopes are covered by the portable corpus runner. Legacy reduceBool native tracing now uses a conservative whole-theorem cone when auxiliary axioms are absent; empty documented-module selections support supplemental-only scopes. Lean's generated `T.ctorIdx`/`T.ctorIdx._impl` pair is no longer reported as a project override (it made 13 Sparkle theorems C1); the test fixture now uses Lean 4.36, which generates that pair. Exact remaining corpus differences are recorded in VALIDATION.md.
