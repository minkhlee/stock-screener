"""Unit tests for scoring helpers (no DB required)."""

from scoring.metrics import cagr, grade_from_score, percentile_rank, recommendation_from, weighted_score
from scoring.valuation import combine_fair_values, graham_number, margin_of_safety, pe_valuation


def test_cagr():
    assert cagr(100, 121, 2) == 0.1
    assert cagr(None, 100, 2) is None
    assert cagr(0, 100, 2) is None


def test_percentile_rank():
    values = [1, 2, 3, 4, 5]
    assert percentile_rank(values, 5, higher_is_better=True) == 100.0
    assert percentile_rank(values, 1, higher_is_better=False) == 100.0


def test_grade_and_reco():
    assert grade_from_score(85) == "A"
    assert grade_from_score(40) == "D"
    assert recommendation_from(80, 0.2) == "buy"
    assert recommendation_from(30, -0.3) == "avoid"


def test_weighted_score():
    score = weighted_score({"a": 80, "b": 60}, {"a": 0.5, "b": 0.5})
    assert score == 70.0


def test_valuation():
    assert pe_valuation(5000, 12) == 60000
    assert graham_number(5000, 20000) is not None
    fair, low, high = combine_fair_values([10, 20, None])
    assert fair == 15
    assert low == 10
    assert high == 20
    assert margin_of_safety(100, 80) == 0.2
