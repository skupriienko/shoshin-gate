# shoshin-pr-gate

Zero-dependency Solomon blind-review diff anonymizer, Aristotelian Hyle AST scorer, differential complexity/LoC Fire-Filter gate, WHY/WHAT/IMPACT rhetorical commit linter, and Historia release changelog compiler.

Built with a Pure Safe Rust worker (`shoshin-pr-worker`, `#![forbid(unsafe_code)]`, zero external crates), exact pure-Python fallback parity, a 9-command CLI, and an 8-tool MCP server (`protocolVersion 2026-07-28`).

## Features

1. **Solomon Blind-Review Diff Anonymizer (`anonymize_solomon_diff`)**: Strips author metadata (`Author:`, `Signed-off-by:`, etc.), strips comments, and normalizes identifiers (`fn_1`, `var_1`) so authors can review their own PRs without self-bias.
2. **Aristotelian Hyle AST Scorer (`score_hyle_ast`)**: Scores Matter (assignments, typed fields, collection literals) vs Form (cyclomatic control-flow branches).
3. **Entropy Fire-Filter Gate (`check_entropy_gate`)**: Differential complexity (`delta_cc`), LoC (`delta_loc`), and `hyle_ratio` gate comparing `base` vs `head`.
4. **Rhetorical Commit Linter (`lint_rhetorical_commit`)**: Enforces subject quality (`<= 72` chars) and `WHY:` / `WHAT:` / `IMPACT:` sections.
5. **Historia Changelog Compiler (`compile_historia_changelog`)**: Compiles structured Markdown release narratives from commit history.

## CLI Commands (9)

- `shoshin-pr-gate anonymize-diff <diff_file>`
- `shoshin-pr-gate hyle-score <source_file>`
- `shoshin-pr-gate entropy-gate <base_file> <head_file>`
- `shoshin-pr-gate lint-commit [--message TEXT | --file PATH]`
- `shoshin-pr-gate compile-changelog <commits_json> [--version 1.0.0]`
- `shoshin-pr-gate audit-pr --diff-file ... --base-file ... --head-file ... --message ...`
- `shoshin-pr-gate verify-license`
- `shoshin-pr-gate benchmark [--iterations 200]`
- `shoshin-pr-gate mcp`

## MCP Server (8 Tools)

Protocol version `2026-07-28` over stdio JSON-RPC 2.0 with a 4 MiB line guard:
`shoshin_anonymize_diff`, `shoshin_hyle_score`, `shoshin_entropy_gate`, `shoshin_lint_commit`, `shoshin_compile_changelog`, `shoshin_audit_pr`, `shoshin_verify_license`, `shoshin_benchmark`.

## License

Apache License 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
