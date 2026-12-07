# shoshin-pr-gate

[![CI](https://github.com/skupriienko/shoshin-pr-gate/actions/workflows/ci.yml/badge.svg)](https://github.com/skupriienko/shoshin-pr-gate/actions/workflows/ci.yml) ![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg) ![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-green.svg) ![Rust Core](https://img.shields.io/badge/rust-pure%20safe%20core-orange.svg)

Zero-dependency blind-review diff anonymizer, AST complexity scorer, differential entropy gate, commit linter, and changelog compiler.

## Why It Exists & Architecture

Code reviews suffer from author bias, noisy formatting diffs, and unflagged complexity spikes. `shoshin-pr-gate` strips identity metadata for blind review, scores structural AST complexity, gates high-entropy changes, lints commit rationale, and compiles structured changelogs with a Pure Safe Rust core.

### Module Layout

- `gate_engine.py` — Composite PR audit engine combining blind-review anonymization, AST scoring, and entropy gating.
- `models.py` — Typed results (`SolomonDiffResult`, `HyleAstScore`, `EntropyGateResult`, `RhetoricalCommitLint`).
- `rust_core/` — Pure Safe Rust worker dispatch with exact pure-Python fallback parity.
- `cli.py` & `mcp_server.py` — 9-subcommand CLI and stdio JSON-RPC 2.0 MCP server.

## Installation

```bash
pip install "git+https://github.com/skupriienko/shoshin-pr-gate.git"
```

Optional Pure Safe Rust worker build (falls back to exact-parity pure Python automatically if not built):

```bash
cargo build --manifest-path rust/Cargo.toml --release
```

## Quickstart

### CLI

```bash
shoshin-pr-gate anonymize-diff --input pr.diff
shoshin-pr-gate audit-pr --input pr.diff
shoshin-pr-gate lint-commit --message "feat(core): add entropy gate"
```

Available CLI subcommands: `anonymize-diff`, `hyle-score`, `entropy-gate`, `lint-commit`, `compile-changelog`, `audit-pr`, `verify-license`, `benchmark`, `mcp`.

### Python API

```python
from shoshin_pr_gate.gate_engine import audit_pr_bundle

report = audit_pr_bundle(diff_text="--- a/app.py\n+++ b/app.py\n@@ -1 +1 @@\n-x=1\n+x=2\n")
print(report)
```

### MCP Server (Stdio JSON-RPC 2.0)

```json
{
  "mcpServers": {
    "shoshin-pr-gate": {
      "command": "shoshin-pr-gate-mcp",
      "args": []
    }
  }
}
```

Exposed MCP tools: `shoshin_anonymize_diff`, `shoshin_hyle_score`, `shoshin_entropy_gate`, `shoshin_lint_commit`, `shoshin_compile_changelog`, `shoshin_audit_pr`, `shoshin_verify_license`, `shoshin_benchmark`.

All MCP tools communicate over newline-delimited JSON-RPC 2.0 on `stdio` with deterministic outputs and zero external network calls.

## Development & Verification

```bash
pytest -q
cargo test --manifest-path rust/Cargo.toml -q
```

See [SECURITY.md](SECURITY.md) for vulnerability reporting.

## License

Licensed under **Apache-2.0**. See [LICENSE](LICENSE) for details.
