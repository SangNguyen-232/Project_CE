"""Paired cluster inference: shared resamples, signs and honest interval scope."""
import numpy as np
import pytest

import glucose_ce.paired as paired


def test_observed_difference_has_model_minus_baseline_units_and_sign():
    result = paired.paired_cluster_bootstrap(
        [0, 10, 20], [2, 8, 24], [5, 5, 25], ["a", "a", "b"],
        seed=41, repetitions=50,
    )
    assert result["observed_difference"]["mae_mg_dl"] == pytest.approx(8 / 3 - 5)
    assert result["observed_difference"]["rmse_mg_dl"] == pytest.approx(np.sqrt(8) - 5)
    assert result["n_rows"] == 3
    assert result["n_groups"] == 2
    assert result["coverage"] == 0.95
    assert "not p-values" in result["sign_frequency_note"]
    assert "hardware-transfer" in result["scope"]
    assert result["model_metrics"]["mard_excluded_zero_reference_n"] == 1


def test_identical_model_and_baseline_give_exactly_zero_interval_everywhere():
    result = paired.paired_cluster_bootstrap(
        [10, 20, 30, 40, 50], [12, 18, 35, 37, 51], [12, 18, 35, 37, 51],
        ["a", "a", "b", "b", "c"], seed=8, repetitions=31,
    )
    for name, interval in result["intervals"].items():
        assert result["observed_difference"][name] == 0
        assert interval["low"] == interval["high"] == 0
        assert interval["contains_zero"] is True
        assert interval["fraction_delta_below_zero"] == 0
        assert interval["fraction_delta_equal_zero"] == 1


def test_bootstrap_is_reproducible_for_the_same_seed():
    args = ([100, 100, 200, 200, 200], [90, 110, 220, 230, 180], [150] * 5, ["a", "a", "b", "b", "b"])
    assert paired.paired_cluster_bootstrap(*args, seed=872, repetitions=67) == paired.paired_cluster_bootstrap(*args, seed=872, repetitions=67)


def test_unequal_groups_are_duplicated_whole_and_model_baseline_share_draw(monkeypatch):
    class Draws:
        def __init__(self):
            self.values = iter([[1, 1], [0, 1], [0, 0]])

        def integers(self, high, size):
            assert (high, size) == (2, 2)
            return np.array(next(self.values))

    monkeypatch.setattr(paired.np.random, "default_rng", lambda seed: Draws())
    # Group a has one row; group b has three. In both arrays the same clusters
    # must be duplicated. Averaging two group means would give a wrong result.
    y = np.array([10, 20, 30, 40])
    p = np.array([11, 24, 36, 48])
    b = np.array([13, 22, 33, 44])
    result = paired.paired_cluster_bootstrap(y, p, b, ["a", "b", "b", "b"], seed=0, repetitions=3)
    draws = [np.array([1, 2, 3, 1, 2, 3]), np.arange(4), np.array([0, 0])]
    expected_mae = [np.mean(np.abs(p[i]-y[i])) - np.mean(np.abs(b[i]-y[i])) for i in draws]
    expected_rmse = [np.sqrt(np.mean((p[i]-y[i])**2)) - np.sqrt(np.mean((b[i]-y[i])**2)) for i in draws]
    for name, values in (("mae_mg_dl", expected_mae), ("rmse_mg_dl", expected_rmse)):
        interval = result["intervals"][name]
        assert interval["low"] == pytest.approx(np.percentile(values, 2.5))
        assert interval["high"] == pytest.approx(np.percentile(values, 97.5))
        assert interval["fraction_delta_below_zero"] == pytest.approx(1 / 3)
        assert interval["contains_zero"] is True


def test_interval_below_zero_reports_conditional_improvement_without_p_value():
    result = paired.paired_cluster_bootstrap([10, 20, 30], [10, 20, 30], [15, 25, 35], ["a", "b", "c"], seed=2, repetitions=11)
    for interval in result["intervals"].values():
        assert interval["low"] == interval["high"] == -5
        assert interval["contains_zero"] is False
        assert interval["fraction_delta_below_zero"] == 1
        assert "conditional" in interval["interpretation"]
    assert not any("p_value" in key for key in result)


def test_custom_coverage_uses_the_requested_two_sided_quantiles(monkeypatch):
    class Draws:
        def __init__(self): self.values = iter([[0, 0], [0, 1], [1, 1]])
        def integers(self, high, size): return np.array(next(self.values))

    monkeypatch.setattr(paired.np.random, "default_rng", lambda seed: Draws())
    result = paired.paired_cluster_bootstrap([0, 0], [1, 9], [3, 3], ["a", "b"], seed=0, repetitions=3, coverage=0.8)
    np.testing.assert_allclose([result["intervals"]["mae_mg_dl"][k] for k in ("low", "high")], np.percentile([-2, 2, 6], [10, 90]))


@pytest.mark.parametrize("reference,prediction,baseline,groups", [
    ([], [], [], []),
    ([1, 2], [1], [1, 2], ["a", "b"]),
    ([1, 2], [1, 2], [1], ["a", "b"]),
    ([1, 2], [1, 2], [1, 2], ["a"]),
    ([[1], [2]], [[1], [2]], [[1], [2]], [["a"], ["b"]]),
    ([1, np.nan], [1, 2], [1, 2], ["a", "b"]),
    ([1, 2], [1, np.inf], [1, 2], ["a", "b"]),
    ([1, 2], [1, 2], [1, np.inf], ["a", "b"]),
    ([-1, 2], [1, 2], [1, 2], ["a", "b"]),
    ([1, 2], [1, 2], [1, 2], ["a", "a"]),
    ([1, 2], [1, 2], [1, 2], [1, np.nan]),
    ([1, 2], [1, 2], [1, 2], ["a", None]),
    ([1, 2], [1, 2], [1, 2], ["a", ""]),
])
def test_invalid_vectors_and_groups_are_rejected(reference, prediction, baseline, groups):
    with pytest.raises(ValueError):
        paired.paired_cluster_bootstrap(reference, prediction, baseline, groups, seed=1, repetitions=10)


@pytest.mark.parametrize("repetitions", [0, 1, 2.5, True])
def test_repetitions_must_be_an_integer_at_least_two(repetitions):
    with pytest.raises(ValueError):
        paired.paired_cluster_bootstrap([1, 2], [1, 2], [1, 2], ["a", "b"], seed=1, repetitions=repetitions)


@pytest.mark.parametrize("coverage", [0, 1, -0.1, 1.1, np.nan, np.inf])
def test_invalid_coverage_is_rejected(coverage):
    with pytest.raises(ValueError):
        paired.paired_cluster_bootstrap([1, 2], [1, 2], [1, 2], ["a", "b"], seed=1, repetitions=10, coverage=coverage)
