# Contributing

Use Python standard-library modules only. Installation supports Python 3.8+; retain straightforward Python 3.6 source compatibility when practical. Run `python -m unittest discover -s tests -v` from the checkout with the fixture's pinned Lean toolchain already installed through elan. Tests run offline without Mathlib and keep temporary build products under `.validation/`.

Explain the exact trust dependency a change detects, give a minimal Lean reproducer, and distinguish descriptive categories from checking profiles. Replay changes must accept Good and reject the deliberately malformed Bad fixture through a kernel error. Axiom-classification changes must preserve the distinction between propositions/arbitrary Sorts and intended uninterpreted inhabited constants. Add behavioral regression coverage when it protects a trust claim.

Keep project inputs read only. Do not execute Lake configuration during discovery, automatically rebuild projects, install toolchains, or silently turn unresolved evidence into C3/C2. Preserve compiler/archiver environment overrides. Keep subprocess execution sequential and bound Lean threads. Treat generated Lean text and command arguments as code; never interpolate shell commands.

Submit a focused pull request with the reproducer, expected profile and validation commands. Contributions are under Apache-2.0. Maintainers fill citation metadata and repository URLs before publishing. Do not put personal contact details, credentials, or machine-specific paths into examples or checked-in validation artifacts.
