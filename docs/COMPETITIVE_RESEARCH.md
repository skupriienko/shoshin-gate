# Competitive Research: `shoshin-gate`

## Executive Summary

Code review quality tooling is fragmented across **cyclomatic complexity analyzers** (**Radon**, **Xenon**, **Lizard**), **commit-message linters** (**commitlint**, **Conventional Commits**), **changelog generators** (**git-cliff**), and **academic blind-review / bias research**. None combine **author-anonymized blind PR diffing (Solomon)**, **AST complexity deltas (Hyle)**, **diff entropy gating**, **rhetorical commit linting**, and **changelog compilation** in a single zero-dependency Python + Pure Safe Rust (`#![forbid(unsafe_code)]`) package with an 8-tool Stdio MCP server.

## Key Research Findings (Cited)

1. **Author identity and familiarity bias skew code review outcomes.** Empirical software engineering research (*Google Research*, `arXiv:2504.18449`) examines how knowing the author influences pushback and leniency during code review—and warns that full anonymization is challenging due to coding-style fingerprints (`arXiv:2208.12553`) ([research.google](https://research.google/), [arXiv:2504.18449](https://arxiv.org/abs/2504.18449), [arXiv:2208.12553](https://arxiv.org/abs/2208.12553)).
2. **Radon + Xenon are the standard Python cyclomatic complexity gate.** Radon computes McCabe cyclomatic complexity, Maintainability Index, and Halstead metrics via Python ASTs; Xenon wraps Radon to fail CI when blocks breach `A`–`F` thresholds ([radon](https://github.com/rubik/radon), [xenon](https://github.com/rubik/xenon)).
3. **Lizard provides multi-language cyclomatic complexity analysis.** Supports C/C++, Java, JS/TS, Python, Go, Ruby, and Swift without complex header/import setups ([terryyin/lizard](https://github.com/terryyin/lizard)).
4. **Conventional Commits + `commitlint` standardize commit history.** Enforces structured `<type>(<scope>): <description>` headers in `commit-msg` hooks and PR CI ([conventionalcommits.org](https://www.conventionalcommits.org/), [commitlint](https://github.com/conventional-changelog/commitlint)).
5. **`git-cliff` is the flagship Rust changelog generator.** Parses Conventional Commits using Jinja-like `cliff.toml` templates at native Rust speed ([git-cliff.org](https://git-cliff.org/), [orhun/git-cliff](https://github.com/orhun/git-cliff)).
6. **Zero-dependency Rust+Python parity makes PR gating effortless for AI agents.** Exposing all 8 functions over `shoshin-gate-mcp` lets coding agents self-audit diffs and commit rationale before opening PRs.

## Competitor Profiles

### 1. `Radon` + `Xenon` (Python Complexity Gate)
- **Architecture:** Python AST complexity calculator (`Radon`) paired with a threshold-enforcing CLI wrapper (`Xenon`).
- **Strengths:** Mature Python ecosystem standard for McCabe cyclomatic complexity and Maintainability Index.
- **Limitations:** No author-anonymized blind diffing, no diff-entropy gating, no commit-rationale linting, no changelog compilation, and no MCP server.

### 2. `Lizard` (Multi-Language Complexity Analyzer)
- **Architecture:** Lightweight multi-language complexity parser supporting 15+ languages.
- **Strengths:** Works across polyglot repositories without full compiler setups.
- **Limitations:** Complexity-only focus; no Solomon anonymization, commit linting, or MCP tools.

### 3. `commitlint` + `git-cliff` (Commit & Changelog Stack)
- **Architecture:** Node.js `commit-msg` validator (`commitlint`) paired with a Rust changelog generator (`git-cliff`).
- **Strengths:** Best-in-class Conventional Commits enforcement and fast template-driven `CHANGELOG.md` generation.
- **Limitations:** No AST complexity delta scoring, no diff entropy gate, no blind-review anonymization.

### 4. Full SAST / AI PR Review Bots (`CodeRabbit`, `Semgrep`)
- **Architecture:** Security static analyzers and cloud LLM PR reviewers.
- **Strengths:** Deep exploitability/vulnerability rules or contextual natural-language review comments.
- **Limitations:** Heavy setup or cloud egress; LLM reviewers are non-deterministic and vulnerable to framing bias.

## Competitive Comparison Matrix

| Dimension | `shoshin-gate` | `Radon` + `Xenon` | `Lizard` | `commitlint` + `git-cliff` | SAST / AI PR Bots |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Author-Anonymized Blind Diff** | **Built-in (Solomon)** | No | No | No | No |
| **AST Complexity Delta** | **Built-in (Hyle)** | Whole-file/block | Whole-file | No | Partial |
| **Diff Entropy Gate** | **Built-in** | No | No | No | No |
| **Commit Rationale Lint** | **Built-in** | No | No | Format (`commitlint`) | Partial |
| **Changelog Compilation** | **Built-in** | No | No | **`git-cliff` (Rust)** | No |
| **Multi-Language Support** | Python AST + text | Python only | **15+ languages** | Language-agnostic | **Broad** |
| **Zero-Egress / Offline** | **Yes** | Yes | Yes | Yes | SAST yes / AI no |
| **Pure Safe Rust Core** | Yes (`forbid(unsafe_code)`) | No | No | `git-cliff` (Rust) | Varies |
| **Stdio MCP Server (8 tools)** | **Built-in** | No | No | No | Rare |
| **Runtime Dependencies** | `dependencies = []` | Python pkg | Python pkg | Node + Rust | Heavy / SaaS |

## When Competitors Are Strictly Superior

- **Choose `Radon` + `Xenon`** when you want established Python-wide Maintainability Index and Halstead reports across an entire codebase.
- **Choose `Lizard`** when enforcing cyclomatic complexity thresholds across polyglot C/C++, Java, Go, JS/TS, and Swift repositories.
- **Choose `commitlint` + `git-cliff`** when you want full Conventional Commits ecosystem plugins and Jinja-templated `CHANGELOG.md` generation in Rust.
- **Choose SAST scanners (e.g., Semgrep)** when auditing security vulnerabilities and exploitability rather than structural complexity and diff entropy.

## Verified Primary Sources

1. `rubik/radon`: https://github.com/rubik/radon
2. `rubik/xenon`: https://github.com/rubik/xenon
3. `terryyin/lizard`: https://github.com/terryyin/lizard
4. Conventional Commits specification: https://www.conventionalcommits.org/
5. `conventional-changelog/commitlint`: https://github.com/conventional-changelog/commitlint
6. `orhun/git-cliff`: https://github.com/orhun/git-cliff
7. Automatic Bias Detection in Source Code Review (`arXiv:2504.18449`): https://arxiv.org/abs/2504.18449
8. On Challenges in Anonymizing Source Code (`arXiv:2208.12553`): https://arxiv.org/abs/2208.12553
9. Google Research — anonymous code review insights: https://research.google/
10. `modelcontextprotocol/python-sdk` (MCP transport reference): https://github.com/modelcontextprotocol/python-sdk

## Evaluation & Adoption Rubric

| Criterion | Question to Ask Before Adopting `shoshin-gate` | Target Answer |
| :--- | :--- | :--- |
| **Blind PR Review** | Do you want author metadata stripped before review? | Yes — Solomon anonymizer |
| **Unified PR Gate** | Do you want AST delta + entropy + commit lint in one CLI? | Yes — `audit_pr_bundle` |
| **Zero-Dep Local MCP** | Do coding agents need pre-PR self-audit tools? | Yes — 8-tool `shoshin-gate-mcp` |
| **Security / SAST** | Are you scanning for CVEs or exploitability? | No — use dedicated SAST |

## Recommended Integration Workflow
1. Run `ruff` / `rustfmt` first so style noise does not inflate entropy scores.
2. Run `shoshin-gate audit-pr --input pr.diff` locally or in CI before requesting human review.
3. Use `shoshin-gate anonymize-diff` for blind review workflows when reducing familiarity bias.
4. Pair with `git-cliff` for highly customized release templates or `Lizard` for polyglot complexity budgets.

## Summary of Differentiators
1. **5-in-1 PR gate:** Solomon anonymization, Hyle AST delta, entropy gate, commit lint, changelog compiler.
2. **Pure Safe Rust core:** `#![forbid(unsafe_code)]` worker with exact pure-Python fallback parity.
3. **Zero runtime dependencies:** `dependencies = []`, Python 3.10–3.13, Apache-2.0.
4. **Research-grounded honesty:** Explicitly notes stylometric de-anonymization limits (`arXiv:2208.12553`).
5. **Dual CLI + 8-tool MCP:** `shoshin-gate` and `shoshin-gate-mcp` (plus legacy aliases).
6. **Hardened QA:** `pytest -W error`, `hypothesis>=6.100.0`, `cargo test`.

## Quick Selection Guide
- **Blind PR diffing + AST delta + entropy + commit lint (CLI + MCP)** -> `shoshin-gate`
- **Python Maintainability Index & Halstead CI gate** -> `Radon` + `Xenon`
- **Polyglot cyclomatic complexity** -> `Lizard`
- **Templated Rust changelog generation** -> `git-cliff`
- **Security vulnerability scanning** -> SAST (e.g., Semgrep)

## Open Questions for Ongoing Evaluation
1. Measuring reviewer-bias reduction in teams combining Solomon anonymization with standardized PR templates.
2. Calibrating entropy-gate thresholds across refactor-heavy vs. feature PRs.
3. Supporting incremental AST deltas beyond Python for polyglot repositories.
4. Publishing reproducible Rust vs. Python fallback benchmark suites (`shoshin-gate benchmark`).
5. Keeping `dependencies = []` across future Python releases.

## Adoption Checklist
- [ ] Run `shoshin-gate audit-pr` on recent PR diffs to calibrate entropy thresholds.
- [ ] Enable `shoshin-gate lint-commit` for commit-rationale checks.
- [ ] Optionally build `rust/` (`cargo build --manifest-path rust/Cargo.toml --release`).
- [ ] Register `shoshin-gate-mcp` in local zero-egress agent configs.
- [ ] Keep `pytest -W error` and `cargo test` green.

## Key Operational Takeaways
- Combining blind diff anonymization, structural complexity deltas, and entropy gating catches noisy PRs *before* reviewer fatigue sets in.
- Zero external runtime dependencies and exact Rust/Python parity keep adoption simple on any developer machine.
- Clearly separating structural review gating from SAST avoids false confidence in security coverage.

## Detailed Comparison Notes
### Why Combining Blind Diffing, AST Delta & Entropy Matters
- Complexity-only tools (`Radon`, `Xenon`, `Lizard`) catch bloated functions but ignore author bias and noisy mega-diffs.
- Commit/changelog tools (`commitlint`, `git-cliff`) enforce message format but never inspect code complexity or diff entropy.
- `shoshin-gate` combines all five checks in one deterministic local CLI and 8-tool MCP server.

## Standards & Ecosystem Alignment
- **Conventional Commits:** Complements `commitlint` and `git-cliff` release workflows.
- **McCabe Cyclomatic Complexity:** Complements `Radon`, `Xenon`, and `Lizard`.
- **Blind Review Literature:** Acknowledges stylometric de-anonymization limits (`arXiv:2208.12553`).
- **Zero Egress:** Strictly local diff and AST analysis.
- **Pure Safe Rust:** `#![forbid(unsafe_code)]` worker with Python parity.
- **Clean Exit Codes:** Drop-in blocking gate for CI/CD.
- **Apache-2.0:** Permissive licensing with `LICENSE` and `NOTICE`.
