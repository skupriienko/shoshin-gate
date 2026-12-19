"""Pure-Python fallback with exact algorithmic parity to Pure Safe Rust shoshin_pr_core."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

_KEYWORDS: frozenset[str] = frozenset(
    {
        "def",
        "fn",
        "class",
        "struct",
        "if",
        "elif",
        "else",
        "for",
        "while",
        "return",
        "import",
        "from",
        "as",
        "with",
        "try",
        "except",
        "finally",
        "raise",
        "yield",
        "async",
        "await",
        "let",
        "mut",
        "pub",
        "use",
        "mod",
        "match",
        "impl",
        "trait",
        "enum",
        "const",
        "static",
        "true",
        "false",
        "True",
        "False",
        "None",
        "self",
        "cls",
        "int",
        "str",
        "float",
        "bool",
        "list",
        "dict",
        "set",
        "tuple",
        "len",
        "range",
        "print",
        "assert",
        "pass",
        "break",
        "continue",
        "in",
        "is",
        "not",
        "and",
        "or",
        "lambda",
        "del",
        "global",
        "nonlocal",
        "type",
        "super",
        "object",
        "Exception",
        "ValueError",
        "TypeError",
        "KeyError",
        "RuntimeError",
        "Path",
        "Any",
        "Option",
        "Result",
        "Some",
        "Ok",
        "Err",
        "Vec",
        "String",
    }
)

_META_PREFIXES: tuple[str, ...] = (
    "author:",
    "from:",
    "date:",
    "signed-off-by:",
    "co-authored-by:",
    "reviewed-by:",
    "committed-by:",
    "commitdate:",
)

_FORM_ONLY: frozenset[str] = frozenset({"def", "class", "with", "try", "finally", "match"})
_BRANCH_KW: frozenset[str] = frozenset(
    {"if", "elif", "for", "while", "except", "case", "and", "or"}
)


def _round4(val: float) -> float:
    return math.floor(val * 10000.0 + 0.5) / 10000.0


def ping() -> dict[str, Any]:
    return {"worker": "python-fallback", "version": "1.0.2", "forbid_unsafe": True}


def _strip_inline_comment(text: str) -> tuple[str, bool]:
    in_single = False
    in_double = False
    escaped = False
    n = len(text)
    i = 0
    while i < n:
        ch = text[i]
        if escaped:
            escaped = False
            i += 1
            continue
        if (in_single or in_double) and ch == "\\":
            escaped = True
            i += 1
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
            i += 1
            continue
        if ch == '"' and not in_single:
            in_double = not in_double
            i += 1
            continue
        if (
            not in_single
            and not in_double
            and (ch == "#" or (ch == "/" and i + 1 < n and text[i + 1] == "/"))
        ):
            return text[:i].rstrip(), True
        i += 1
    return text, False


def _normalize_code_line(
    line: str,
    fn_map: dict[str, str],
    var_map: dict[str, str],
) -> str:
    out: list[str] = []
    n = len(line)
    i = 0
    prev_word = ""
    in_single = False
    in_double = False
    escaped = False

    while i < n:
        ch = line[i]
        if in_single or in_double:
            out.append(ch)
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif (in_single and ch == "'") or (in_double and ch == '"'):
                in_single = False
                in_double = False
            i += 1
            continue
        if ch == "'":
            in_single = True
            out.append(ch)
            i += 1
            continue
        if ch == '"':
            in_double = True
            out.append(ch)
            i += 1
            continue
        if ch.isascii() and (ch.isalpha() or ch == "_"):
            start = i
            while i < n and line[i].isascii() and (line[i].isalnum() or line[i] == "_"):
                i += 1
            ident = line[start:i]
            if ident in _KEYWORDS:
                out.append(ident)
                prev_word = ident
            elif prev_word in ("def", "fn"):
                mapped = fn_map.get(ident)
                if mapped is None:
                    mapped = f"fn_{len(fn_map) + 1}"
                    fn_map[ident] = mapped
                out.append(mapped)
                prev_word = ident
            elif ident in fn_map:
                out.append(fn_map[ident])
                prev_word = ident
            else:
                mapped = var_map.get(ident)
                if mapped is None:
                    mapped = f"var_{len(var_map) + 1}"
                    var_map[ident] = mapped
                out.append(mapped)
                prev_word = ident
            continue
        if not (ch.isascii() and ch.isspace()):
            prev_word = ""
        out.append(ch)
        i += 1
    return "".join(out)


def anonymize_solomon_diff(diff_text: str) -> dict[str, Any]:
    """Strip author metadata, strip comments, and normalize identifiers in a unified diff."""
    fn_map: dict[str, str] = {}
    var_map: dict[str, str] = {}
    stripped_metadata_count = 0
    stripped_comment_count = 0
    out_lines: list[str] = []

    if diff_text:
        for raw_line in diff_text.split("\n"):
            trimmed_lower = raw_line.lstrip().lower()
            if any(trimmed_lower.startswith(p) for p in _META_PREFIXES):
                stripped_metadata_count += 1
                continue
            if raw_line.startswith(("diff --git ", "index ", "--- ", "+++ ", "@@ ")):
                out_lines.append(raw_line)
                continue
            if raw_line and raw_line[0] in ("+", "-", " "):
                prefix = raw_line[0]
                body = raw_line[1:]
                no_comment, had_comment = _strip_inline_comment(body)
                if had_comment:
                    stripped_comment_count += 1
                norm_body = _normalize_code_line(no_comment, fn_map, var_map)
                out_lines.append(f"{prefix}{norm_body}")
                continue
            no_comment, had_comment = _strip_inline_comment(raw_line)
            if had_comment:
                stripped_comment_count += 1
            out_lines.append(_normalize_code_line(no_comment, fn_map, var_map))

    return {
        "anonymized_diff": "\n".join(out_lines),
        "stripped_metadata_count": stripped_metadata_count,
        "stripped_comment_count": stripped_comment_count,
        "normalized_fn_count": len(fn_map),
        "normalized_var_count": len(var_map),
        "identifier_map_size": len(fn_map) + len(var_map),
    }


def _tokenize_words_and_symbols(line: str) -> list[str]:
    tokens: list[str] = []
    n = len(line)
    i = 0
    in_single = False
    in_double = False
    escaped = False

    while i < n:
        ch = line[i]
        if in_single or in_double:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif (in_single and ch == "'") or (in_double and ch == '"'):
                in_single = False
                in_double = False
            i += 1
            continue
        if ch == "'":
            in_single = True
            i += 1
            continue
        if ch == '"':
            in_double = True
            i += 1
            continue
        if ch.isascii() and (ch.isalpha() or ch == "_"):
            start = i
            while i < n and line[i].isascii() and (line[i].isalnum() or line[i] == "_"):
                i += 1
            tokens.append(line[start:i])
            continue
        if ch in "=!< >+-*/:" and ch != " ":
            if i + 1 < n and line[i + 1] == "=":
                tokens.append(line[i : i + 2])
                i += 2
                continue
            tokens.append(ch)
            i += 1
            continue
        if ch in "[{":
            tokens.append(ch)
        i += 1
    return tokens


def score_hyle_ast(
    source: str,
    *,
    matter_weight: float = 1.0,
    form_weight: float = 1.5,
) -> dict[str, Any]:
    """Score Python source Matter (data/assignments) vs Form (cyclomatic control-flow)."""
    loc = 0
    matter_score = 0
    form_score = 0
    branch_count = 0

    for raw_line in source.splitlines():
        trimmed = raw_line.strip()
        if not trimmed or trimmed.startswith("#"):
            continue
        loc += 1
        code, _ = _strip_inline_comment(trimmed)
        tokens = _tokenize_words_and_symbols(code)
        has_assign = False
        t_len = len(tokens)
        for idx, tok in enumerate(tokens):
            if tok == "=":
                has_assign = True
            elif tok in ("[", "{") or (
                tok == ":" and idx > 0 and idx + 1 < t_len and not trimmed.endswith(":")
            ):
                matter_score += 1
            elif tok in _FORM_ONLY:
                form_score += 1
            elif tok in _BRANCH_KW:
                form_score += 1
                branch_count += 1
        if has_assign:
            matter_score += 1

    cyclomatic_complexity = 0 if loc == 0 else 1 + branch_count
    hyle_ratio = _round4(matter_score / max(1, form_score))
    weighted_hyle_index = _round4(matter_score * matter_weight + form_score * form_weight)
    if loc == 0:
        verdict = "empty"
    elif hyle_ratio > 2.5 and cyclomatic_complexity > 10:
        verdict = "critical_bloat"
    elif hyle_ratio > 2.5:
        verdict = "matter_bloat"
    elif cyclomatic_complexity > 10:
        verdict = "form_complex"
    else:
        verdict = "balanced"

    return {
        "loc": loc,
        "matter_score": matter_score,
        "form_score": form_score,
        "cyclomatic_complexity": cyclomatic_complexity,
        "hyle_ratio": hyle_ratio,
        "weighted_hyle_index": weighted_hyle_index,
        "verdict": verdict,
    }


def check_entropy_gate(
    base_source: str,
    head_source: str,
    *,
    max_delta_cc: int = 5,
    max_delta_loc: int = 80,
    max_hyle_ratio: float = 3.0,
) -> dict[str, Any]:
    """Run differential complexity/LoC Fire-Filter gate between base and head Python source."""
    base = score_hyle_ast(base_source, matter_weight=1.0, form_weight=1.5)
    head = score_hyle_ast(head_source, matter_weight=1.0, form_weight=1.5)

    delta_loc = int(head["loc"]) - int(base["loc"])
    delta_cc = int(head["cyclomatic_complexity"]) - int(base["cyclomatic_complexity"])
    delta_matter = int(head["matter_score"]) - int(base["matter_score"])
    delta_form = int(head["form_score"]) - int(base["form_score"])
    head_hyle_ratio = float(head["hyle_ratio"])

    violations: list[str] = []
    if delta_cc > max_delta_cc:
        violations.append(f"delta_cc {delta_cc} exceeds max_delta_cc {max_delta_cc}")
    if delta_loc > max_delta_loc:
        violations.append(f"delta_loc {delta_loc} exceeds max_delta_loc {max_delta_loc}")
    if head_hyle_ratio > max_hyle_ratio:
        violations.append(
            f"head_hyle_ratio {head_hyle_ratio} exceeds max_hyle_ratio {max_hyle_ratio}"
        )

    passed = len(violations) == 0
    return {
        "passed": passed,
        "fire_filter_status": "PASS" if passed else "BLOCK",
        "delta_loc": delta_loc,
        "delta_cc": delta_cc,
        "delta_matter": delta_matter,
        "delta_form": delta_form,
        "head_hyle_ratio": head_hyle_ratio,
        "violations": violations,
    }


def lint_rhetorical_commit(message: str) -> dict[str, Any]:
    """Lint a commit message for subject quality and WHY/WHAT/IMPACT rhetorical structure."""
    lines = message.splitlines()
    subject = ""
    body_start = 0
    for idx, line in enumerate(lines):
        t = line.strip()
        if t:
            subject = t
            body_start = idx + 1
            break

    current: str | None = None
    sections: dict[str, list[str]] = {}
    for line in lines[body_start:]:
        trimmed = line.strip()
        lower = trimmed.lower()
        if lower.startswith("why:"):
            current = "WHY"
            rest = trimmed[4:].strip()
            if rest:
                sections.setdefault("WHY", []).append(rest)
        elif lower.startswith("what:"):
            current = "WHAT"
            rest = trimmed[5:].strip()
            if rest:
                sections.setdefault("WHAT", []).append(rest)
        elif lower.startswith("impact:"):
            current = "IMPACT"
            rest = trimmed[7:].strip()
            if rest:
                sections.setdefault("IMPACT", []).append(rest)
        elif current is not None and trimmed:
            sections.setdefault(current, []).append(trimmed)

    has_why = bool(sections.get("WHY"))
    has_what = bool(sections.get("WHAT"))
    has_impact = bool(sections.get("IMPACT"))

    missing_sections: list[str] = []
    if not has_why:
        missing_sections.append("WHY")
    if not has_what:
        missing_sections.append("WHAT")
    if not has_impact:
        missing_sections.append("IMPACT")

    subject_length = len(subject)
    warnings: list[str] = []
    if not subject:
        warnings.append("Empty commit subject")
    elif subject_length > 72:
        warnings.append("Subject exceeds 72 characters")

    subject_pts = 0 if not subject else (25 if subject_length <= 72 else 15)
    score = (
        subject_pts + (25 if has_why else 0) + (25 if has_what else 0) + (25 if has_impact else 0)
    )
    ok = bool(subject) and has_why and has_what and has_impact

    return {
        "ok": ok,
        "score": score,
        "subject": subject,
        "subject_length": subject_length,
        "has_why": has_why,
        "has_what": has_what,
        "has_impact": has_impact,
        "missing_sections": missing_sections,
        "warnings": warnings,
    }


def compile_historia_changelog(
    commits: Sequence[Mapping[str, Any]],
    *,
    version: str = "1.0.2",
) -> dict[str, Any]:
    """Compile a structured Markdown release narrative from commit records."""
    order = ("Features", "Fixes", "Refactors", "Docs & Tests", "Other")
    buckets: dict[str, list[str]] = {k: [] for k in order}
    commit_count = 0
    compliant_count = 0

    for item in commits:
        msg = str(item.get("message") or "")
        sha_raw = str(item.get("sha") or "unknown")
        short_sha = sha_raw[:7] if sha_raw else "unknown"
        lint = lint_rhetorical_commit(msg)
        subject = str(lint["subject"])
        if not subject:
            continue
        commit_count += 1
        if lint["ok"]:
            compliant_count += 1
        lower = subject.lower()
        if lower.startswith("feat"):
            cat = "Features"
        elif lower.startswith("fix"):
            cat = "Fixes"
        elif lower.startswith(("refactor", "perf")):
            cat = "Refactors"
        elif lower.startswith(("docs", "test")):
            cat = "Docs & Tests"
        else:
            cat = "Other"
        buckets[cat].append(f"- [{short_sha}] {subject}")

    md_lines = [f"# Changelog v{version}"]
    sections: dict[str, int] = {}
    for cat in order:
        items = buckets[cat]
        sections[cat] = len(items)
        if items:
            md_lines.append("")
            md_lines.append(f"## {cat}")
            md_lines.extend(items)

    compliance_rate = 1.0 if commit_count == 0 else _round4(compliant_count / commit_count)
    return {
        "version": version,
        "commit_count": commit_count,
        "compliant_count": compliant_count,
        "compliance_rate": compliance_rate,
        "sections": sections,
        "markdown": "\n".join(md_lines),
    }
