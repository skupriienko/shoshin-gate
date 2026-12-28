# shoshin-gate

![Version](https://img.shields.io/badge/version-1.0.1-blue.svg) [![CI](https://github.com/skupriienko/shoshin-gate/actions/workflows/ci.yml/badge.svg)](https://github.com/skupriienko/shoshin-gate/actions/workflows/ci.yml) ![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg) ![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-green.svg) ![Rust Core](https://img.shields.io/badge/rust-pure%20safe%20core-orange.svg)

> Stop rubber-stamping noisy, high-entropy PRs — anonymize diffs for blind review, gate AST complexity spikes, lint commit rationale, and compile changelogs.

## The Problem: Noisy High-Entropy PRs and Review Bias

Code reviews fail when reviewers skim past complexity spikes because of who opened the PR, or burn time decoding vague commit messages and unsplit mega-diffs. `shoshin-gate` strips author identity metadata for blind review, scores AST complexity deltas, blocks high-entropy churn before review, lints commit rationale, and compiles structured changelogs with a Pure Safe Rust core.

## Installation

```bash
pip install "git+https://github.com/skupriienko/shoshin-gate.git"
```

Optional Pure Safe Rust worker build (falls back to exact-parity pure Python automatically if not built):

```bash
cargo build --manifest-path rust/Cargo.toml --release
```

## Quickstart

See below for `shoshin-gate` details and runnable verification examples.


### CLI

```bash
shoshin-gate anonymize-diff --input pr.diff
shoshin-gate audit-pr --input pr.diff
shoshin-gate lint-commit --message "feat(core): add entropy gate"
```

Available CLI subcommands: `anonymize-diff`, `hyle-score`, `entropy-gate`, `lint-commit`, `compile-changelog`, `audit-pr`, `verify-license`, `benchmark`, `mcp`.

### Python API

```python
from shoshin_gate.gate_engine import audit_pr_bundle

report = audit_pr_bundle(
    diff_text="--- a/app.py\n+++ b/app.py\n@@ -1 +1 @@\n-x=1\n+x=2\n",
    base_source="x = 1\n",
    head_source="x = 2\n",
    commit_message="fix(core): update threshold",
)
print(report["verdict"])
```

See [`examples/quickstart.py`](examples/quickstart.py) for a runnable example and [`docs/spec.md`](docs/spec.md) for the specification.

### MCP Server (Stdio JSON-RPC 2.0)

```json
{
  "mcpServers": {
    "shoshin-gate": {
      "command": "shoshin-gate-mcp",
      "args": []
    }
  }
}
```

## Competitive Comparison Matrix

| Capability | `shoshin-gate` | `Radon` + `Xenon` | `Lizard` | `commitlint` + `git-cliff` |
| :--- | :---: | :---: | :---: | :---: |
| Author-anonymized blind diff | Built-in (Solomon) | No | No | No |
| AST complexity delta | Built-in (Hyle) | Whole-file | Whole-file | No |
| Commit rationale lint | Built-in | No | No | Format (`commitlint`) |
| Runtime dependencies | `0` (stdlib + Rust) | Python pkg | Python pkg | Node + Rust |

See [Architecture](docs/ARCHITECTURE.md) and [Competitive Research](docs/COMPETITIVE_RESEARCH.md).

## Technical Architecture & Specialist Reference

- **`gate_engine.py`**: Composite PR audit engine (`audit_pr_bundle`) combining Solomon anonymization, Hyle AST scoring, entropy gating, and rhetorical commit linting.
- **`models.py`**: Typed result models (`SolomonDiffResult`, `HyleAstScore`, `EntropyGateResult`, `RhetoricalCommitLint`).
- **`rust_core/` & `rust/`**: `#![forbid(unsafe_code)]` Pure Safe Rust worker (`shoshin-pr-worker`) with exact pure-Python fallback parity.
- **`cli.py` & `mcp_server.py`**: 9-subcommand CLI and 8-tool stdio JSON-RPC 2.0 MCP server (`shoshin_anonymize_diff`, `shoshin_hyle_score`, `shoshin_entropy_gate`, `shoshin_lint_commit`, `shoshin_compile_changelog`, `shoshin_audit_pr`, `shoshin_verify_license`, `shoshin_benchmark`).

## When NOT to Use

- Automated security vulnerability scanning or SAST — `shoshin-gate` measures structural complexity and diff entropy, not exploitability.
- Auto-formatting or style fixing — use `ruff` or `rustfmt` before running the gate.
- Large binary or vendored asset diffs where AST complexity and line-entropy thresholds are not meaningful.

## Maintainer

Serhii Kupriienko (@skupriienko) — https://github.com/skupriienko · https://skupriienko.github.io/

## Development & Verification

```bash
pytest -q
cargo test --manifest-path rust/Cargo.toml -q
```

See [SECURITY.md](SECURITY.md) for vulnerability reporting.

## License

Licensed under **Apache-2.0**. See [LICENSE](LICENSE) for details.
