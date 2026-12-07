"""Typed data models for shoshin-pr-gate."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class SolomonDiffResult:
    """Result of Solomon blind-review diff anonymization."""

    anonymized_diff: str
    stripped_metadata_count: int
    stripped_comment_count: int
    normalized_fn_count: int
    normalized_var_count: int
    identifier_map_size: int


@dataclass(frozen=True)
class HyleAstScore:
    """Aristotelian Matter-vs-Form AST score for Python source."""

    loc: int
    matter_score: int
    form_score: int
    cyclomatic_complexity: int
    hyle_ratio: float
    weighted_hyle_index: float
    verdict: str


@dataclass(frozen=True)
class EntropyGateResult:
    """Differential complexity and LoC Fire-Filter gate result."""

    passed: bool
    fire_filter_status: str
    delta_loc: int
    delta_cc: int
    delta_matter: int
    delta_form: int
    head_hyle_ratio: float
    violations: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class RhetoricalCommitLint:
    """WHY/WHAT/IMPACT rhetorical commit lint report."""

    ok: bool
    score: int
    subject: str
    subject_length: int
    has_why: bool
    has_what: bool
    has_impact: bool
    missing_sections: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
