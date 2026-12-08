# shoshin-gate Specification

## Purpose

`shoshin-gate` enforces deterministic quality and objectivity gates on pull requests before human review. It removes author identity signals for blind review, measures AST structural complexity deltas, gates high-entropy churn, lints commit rationale, and compiles structured changelogs.

## Pipeline Components

1. **Solomon Diff Anonymizer (`anonymize-diff`)**: Strips author names, emails, and identity headers from unified diffs so reviewers evaluate code rather than reputation.
2. **Hyle AST Scorer (`hyle-score`)**: Computes structural complexity metrics (cyclomatic complexity, LOC, nesting) on source files.
3. **Differential Entropy Gate (`entropy-gate`)**: Compares base vs. head complexity and rejects PRs exceeding `max_delta_cc`, `max_delta_loc`, or `max_hyle_ratio`.
4. **Rhetorical Commit Linter (`lint-commit`)**: Checks commit messages for concrete scope and rationale instead of vague filler.
5. **Historia Changelog Compiler (`compile-changelog`)**: Groups validated commits into deterministic release notes.

## Execution Backends

- **Pure Safe Rust worker (`shoshin-pr-worker`)**: `#![forbid(unsafe_code)]`, line-delimited JSON over stdio.
- **Pure-Python fallback (`shoshin_gate.rust_core.fallback`)**: exact parity implementation when the compiled Rust binary is absent.
- **CLI & MCP**: 9 CLI subcommands (`anonymize-diff`, `hyle-score`, `entropy-gate`, `lint-commit`, `compile-changelog`, `audit-pr`, `verify-license`, `benchmark`, `mcp`) and 8 stdio JSON-RPC 2.0 MCP tools (`shoshin-gate-mcp`).
