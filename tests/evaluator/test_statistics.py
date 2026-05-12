from evaluator.statistics import pass_rate, wilson_interval


def test_pass_rate_returns_zero_for_empty_total() -> None:
    assert pass_rate(successes=0, total=0) == 0.0


def test_pass_rate_divides_successes_by_total() -> None:
    assert pass_rate(successes=3, total=4) == 0.75


def test_wilson_interval_returns_zero_bounds_for_empty_total() -> None:
    assert wilson_interval(successes=0, total=0) == (0.0, 0.0)


def test_wilson_interval_bounds_rate() -> None:
    lower, upper = wilson_interval(successes=8, total=8)

    assert 0.0 <= lower <= 1.0
    assert 0.0 <= upper <= 1.0
    assert lower < upper
