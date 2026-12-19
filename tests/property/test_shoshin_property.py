"""Hypothesis property tests for shoshin-gate."""

from __future__ import annotations

from hypothesis import given
from hypothesis import strategies as st

from shoshin_gate import (
    anonymize_solomon_diff_raw,
    lint_rhetorical_commit_raw,
    score_hyle_ast_raw,
)


@given(
    st.text(alphabet=st.characters(min_codepoint=32, max_codepoint=126), min_size=0, max_size=200)
)
def test_hyle_score_bounds(source: str) -> None:
    res = score_hyle_ast_raw(source, backend="python")
    assert res["loc"] >= 0
    assert res["matter_score"] >= 0
    assert res["form_score"] >= 0
    assert res["hyle_ratio"] >= 0.0


@given(st.text(alphabet="abcdefghijklmnopqrstuvwxyz_0123456789 \n+-#:", min_size=0, max_size=150))
def test_solomon_anonymizer_never_crashes(diff_text: str) -> None:
    res = anonymize_solomon_diff_raw(diff_text, backend="python")
    assert res["identifier_map_size"] == res["normalized_fn_count"] + res["normalized_var_count"]


@given(st.text(min_size=0, max_size=100))
def test_rhetorical_commit_score_range(msg: str) -> None:
    res = lint_rhetorical_commit_raw(msg, backend="python")
    assert 0 <= res["score"] <= 100
