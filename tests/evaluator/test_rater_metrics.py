import pytest

from evaluator.rater_metrics import cohen_kappa


def test_cohen_kappa_returns_one_for_perfect_agreement() -> None:
    assert cohen_kappa([1, 2, 3, 4], [1, 2, 3, 4]) == 1.0


def test_cohen_kappa_returns_partial_agreement_in_valid_range() -> None:
    score = cohen_kappa([1, 1, 2, 2, 3], [1, 2, 2, 3, 3])

    assert 0.0 < score < 1.0
    assert score == 0.4118


def test_cohen_kappa_returns_zero_for_empty_vectors() -> None:
    assert cohen_kappa([], []) == 0.0


def test_cohen_kappa_raises_for_mismatched_lengths() -> None:
    with pytest.raises(ValueError, match="same length"):
        cohen_kappa([1, 2], [1])
