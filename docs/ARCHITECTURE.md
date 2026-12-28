# Architecture: `shoshin-gate` (v1.0.2)

`shoshin-gate` stops rubber-stamping noisy, high-entropy PRs. It anonymizes diffs for blind review (**Solomon**), scores AST complexity deltas (**Hyle**), blocks high-entropy churn (**Entropy Gate**), lints commit rationale (**Rhetorical Commit Lint**), and compiles changelogs—backed by a **Pure Safe Rust (`#![forbid(unsafe_code)]`) worker (`shoshin-pr-worker`)** with exact pure-Python fallback parity and zero runtime dependencies (`dependencies = []`).

## System Pipeline (ASCII Architecture)

```text
+-----------------------------------------------------------------------+
|  Entrypoints: CLI (`shoshin-gate` | `shoshin-pr-gate`) | 8-Tool MCP   |
+-----------------------------------------------------------------------+
                                   |
                                   v
+-----------------------------------------------------------------------+
|  Plane 1: Composite PR Audit Engine (`gate_engine.py`)                |
|    - Solomon anonymizer : strips author identity for blind PR review  |
|    - Hyle AST scorer    : base vs. head AST complexity delta          |
|    - Entropy gate       : detects noisy, unsplit high-entropy diffs   |
|    - Commit lint        : rhetorical rationale & message quality      |
|    - Changelog compiler : structured release notes from commits       |
+-----------------------------------------------------------------------+
                                   |
                                   v
+-----------------------------------------------------------------------+
|  Plane 2: Dual-Backend Core (`rust_core/` & `rust/` | Python Parity)  |
|  - `#![forbid(unsafe_code)]` Pure Safe Rust worker (`shoshin-pr-worker`)
|  - Automatic exact-parity pure-Python fallback when unbuilt           |
+-----------------------------------------------------------------------+
                                   |
                                   v
+-----------------------------------------------------------------------+
|  Plane 3: Typed Models (`models.py`) & Verdict Output (JSON / CLI)    |
|  - `SolomonDiffResult`, `HyleAstScore`, `EntropyGateResult`,          |
|    `RhetoricalCommitLint`                                             |
+-----------------------------------------------------------------------+
```

## Module Layout & Real Symbols

| Module Path | Responsibility | Key Symbols / Contracts |
| :--- | :--- | :--- |
| `src/shoshin_gate/gate_engine.py` | Composite PR audit engine | `audit_pr_bundle` (Solomon + Hyle + Entropy + Commit Lint) |
| `src/shoshin_gate/models.py` | Typed result dataclasses | `SolomonDiffResult`, `HyleAstScore`, `EntropyGateResult`, `RhetoricalCommitLint` |
| `src/shoshin_gate/rust_core/` | Native bridge & parity | Connects to `rust/` (`shoshin-pr-worker`) with pure-Python fallback |
| `src/shoshin_gate/cli.py` | CLI entrypoints (`shoshin-gate`, `shoshin-pr-gate`) | 9 subcommands (`anonymize-diff`, `hyle-score`, `entropy-gate`, `lint-commit`, `compile-changelog`, `audit-pr`, `verify-license`, `benchmark`, `mcp`) |
| `src/shoshin_gate/mcp_server.py` | Stdio MCP server (`shoshin-gate-mcp`, `shoshin-pr-gate-mcp`) | 8 MCP tools (`shoshin_anonymize_diff`, `shoshin_hyle_score`, `shoshin_entropy_gate`, `shoshin_lint_commit`, `shoshin_compile_changelog`, `shoshin_audit_pr`, `shoshin_verify_license`, `shoshin_benchmark`) |
| `src/shoshin_gate/py.typed` | PEP 561 typing marker | Typing metadata across Python 3.10–3.13 |

## Core Correctness Invariants

1. **Author-Identity Stripping (Blind Review):** Solomon anonymization strips author headers, emails, and identifying metadata from unified diffs to reduce prestige and familiarity bias.
2. **Pure Safe Rust Parity:** `rust/` (`shoshin-pr-worker`) compiles under `#![forbid(unsafe_code)]`; if absent, pure-Python fallback delivers identical outputs.
3. **Zero Runtime Dependencies:** `dependencies = []` in `pyproject.toml`; pure stdlib Python `>=3.10`.
4. **Zero-Egress Execution:** PR diffs, source files, and commit messages are analyzed locally with zero network telemetry.
5. **Composite Verdict Determinism:** `audit_pr_bundle` yields reproducible verdicts for identical diff, source, and commit inputs.
6. **Non-Security Scope:** Measures structural complexity and diff entropy—not exploitability or SAST vulnerabilities.

## End-to-End Execution Flow

1. **Ingest:** Accept unified diff, base/head source, and commit message via CLI or `shoshin-gate-mcp`.
2. **Anonymize (Solomon):** Strip author metadata for blind review (`SolomonDiffResult`).
3. **Score AST (Hyle):** Compare base vs. head AST complexity (`HyleAstScore`).
4. **Gate Entropy:** Evaluate line-entropy and churn noise (`EntropyGateResult`).
5. **Lint Commit:** Check rhetorical rationale quality (`RhetoricalCommitLint`).
6. **Emit Verdict:** Return composite JSON report, changelog output, or benchmark stats.

## Typing, Quality & Verification Gates

- **Type Checking:** `mypy` (`python_version = "3.10"`, `warn_return_any = true`, `warn_unused_configs = true`).
- **Linting & Style:** `ruff` (`line-length = 100`, `target-version = "py310"`).
- **Testing Matrix:** `pytest -W error`, `hypothesis>=6.100.0`, and `cargo test --manifest-path rust/Cargo.toml -q`.
- **Compatibility:** POSIX Linux & macOS, Python 3.10–3.13. Apache-2.0 licensed (`LICENSE`, `NOTICE`).

## Performance & Resource Profile

| Stage | Complexity | Backend | Network Egress |
| :--- | :---: | :---: | :---: |
| Solomon diff anonymization | `O(n)` diff bytes | Safe Rust / Python | None (0 bytes) |
| Hyle AST complexity delta | `O(n)` source bytes | Python AST | None (0 bytes) |
| Entropy gate scoring | `O(n)` diff lines | Safe Rust / Python | None (0 bytes) |
| Commit lint & changelog | `O(m)` commit text | Python stdlib | None (0 bytes) |

## AIAG-VDA FMEA (Failure Modes & Effects Analysis)

| # | Failure Mode | Effect | S | O | D | RPN | Mitigation |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| 1 | Author email/handle leaks in anonymized diff | Blind review compromised | 8 | 2 | 2 | 32 | Strict header/metadata scrubbing tests |
| 2 | Rust worker missing in local env | Degraded batch speed | 3 | 4 | 2 | 24 | Exact-parity pure-Python fallback |
| 3 | Unparseable syntax in base/head source | AST scorer crash | 6 | 3 | 2 | 36 | Graceful parse error reporting |
| 4 | Binary/vendored diff triggers noise | False entropy block | 5 | 3 | 2 | 30 | Documented non-goal & threshold guards |
| 5 | Empty commit message passed | Crash in commit linter | 5 | 2 | 2 | 20 | Explicit empty-string guard |
| 6 | Non-UTF-8 diff payload | Unhandled decode error | 4 | 3 | 2 | 24 | Clean UTF-8 check |
| 7 | Stylometric de-anonymization by human | Residual author bias | 4 | 4 | 4 | 64 | Documented limitation from empirical research |

## Security & Operational Boundaries

- **See `SECURITY.md`:** Vulnerability reporting policy is included in the repository.
- **No Code Execution:** Parses diffs and ASTs statically without executing PR code.
- **Non-Goals:** `shoshin-gate` is not a SAST vulnerability scanner, not an auto-formatter (`ruff`/`rustfmt`), and not designed for large binary/vendored diffs.

## CLI & MCP Aliases
- CLI: `shoshin-gate` and legacy alias `shoshin-pr-gate` (9 subcommands).
- MCP: `shoshin-gate-mcp` and legacy alias `shoshin-pr-gate-mcp` (8 tools).
- Interactive Lab: `https://skupriienko.github.io/shoshin-gate/`
- Packaging: `setuptools>=75.0.0`, Apache-2.0 (`LICENSE`, `NOTICE`).

## Verification & Release Hygiene
- Zero external runtime dependencies (`dependencies = []`).
- Pure Safe Rust worker (`shoshin-pr-worker`) compiles under `#![forbid(unsafe_code)]`.
- Exact pure-Python fallback parity verified by `pytest -W error` and `hypothesis>=6.100.0`.
- `cargo test --manifest-path rust/Cargo.toml -q` verifies the Rust data plane.
- `SECURITY.md` documents vulnerability reporting.
- `LICENSE` and `NOTICE` ship with Apache-2.0 terms.
