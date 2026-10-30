"""Hand-calculated units/signs and resampling at the composition-group level."""
import numpy as np
import pytest

import glucose_ce.metrics as metrics


def test_errors_keep_zero_reference_rows_except_in_mard():
    result = metrics.errors([0, 100, 200, 0], [8, 110, 180, -2])
    assert result["n"] == 4
    assert result["mae_mg_dl"] == 10
    assert result["rmse_mg_dl"] == pytest.approx(np.sqrt(142))
    assert result["bias_mg_dl"] == -1  # prediction minus reference
    assert result["mard_percent"] == pytest.approx(10)
    assert result["mard_n"] == 2
    assert result["mard_excluded_zero_reference_n"] == 2
    assert result["negative_prediction_n"] == 1


def test_bias_is_positive_for_overprediction_and_negative_for_underprediction():
    assert metrics.errors([100, 200], [120, 220])["bias_mg_dl"] == 20
    assert metrics.errors([100, 200], [80, 180])["bias_mg_dl"] == -20


def test_all_zero_reference_has_no_relative_error_metric():
    result = metrics.errors([0, 0], [5, -5])
    assert result["mard_percent"] is None
    assert result["mard_n"] == 0
    assert result["mae_mg_dl"] == 5


@pytest.mark.parametrize("reference,prediction", [
    ([], []),
    ([100, 200], [100]),
    ([[100], [200]], [[100], [200]]),
    ([100, 200], [[100], [200]]),
    ([np.nan], [100]),
    ([100], [np.inf]),
    ([-1], [10]),
])
def test_errors_reject_invalid_concentrations_or_shapes(reference, prediction):
    with pytest.raises(ValueError):
        metrics.errors(reference, prediction)


def test_group_statistics_and_selection_do_not_confuse_sample_with_group_weight():
    reference = [100, 100, 100]
    prediction = [101, 101, 110]
    groups = ["a", "a", "b"]
    by_group = metrics.group_errors(reference, prediction, groups)
    assert [r["n"] for r in by_group] == [2, 1]
    assert [r["rmse_mg_dl"] for r in by_group] == [1, 10]
    result = metrics.selection_score(reference, prediction, groups)
    assert result["mae_mg_dl"] == 4
    assert result["rmse_mg_dl"] == pytest.approx(np.sqrt(34))
    assert result["group_rmse_p90_mg_dl"] == pytest.approx(9.1)
    assert result["score_mg_dl"] == pytest.approx((np.sqrt(34) + 4 + 4 + 9.1) / 4)


def test_cluster_bootstrap_is_seeded_and_records_conditional_scope():
    y = [10, 10, 20, 20, 20, 30]
    p = [8, 9, 27, 28, 29, 31]
    g = ["a", "a", "b", "b", "b", "c"]
    first = metrics.cluster_bootstrap(y, p, g, seed=872, repetitions=43)
    second = metrics.cluster_bootstrap(y, p, g, seed=872, repetitions=43)
    assert first == second
    assert first["groups"] == 3
    assert first["coverage"] == 0.95
    assert "fixed model" in first["scope"]
    for interval in first["intervals"].values():
        assert interval["valid_draws"] == 43
        assert interval["low"] <= interval["high"]


def test_cluster_bootstrap_repeats_whole_unequal_sized_groups(monkeypatch):
    # Controlled draws show whether a duplicated cluster retains every member.
    class Draws:
        def __init__(self):
            self.values = iter([[1, 1], [0, 1], [0, 0]])

        def integers(self, high, size):
            assert (high, size) == (2, 2)
            return np.array(next(self.values))

    monkeypatch.setattr(metrics.np.random, "default_rng", lambda seed: Draws())
    observed = []
    actual_errors = metrics.errors

    def observe(y, p):
        observed.append((list(y), list(p)))
        return actual_errors(y, p)

    monkeypatch.setattr(metrics, "errors", observe)
    result = metrics.cluster_bootstrap(
        [10, 20, 100, 110, 120], [8, 18, 108, 118, 128],
        ["a", "a", "b", "b", "b"], seed=0, repetitions=3,
    )
    assert observed[-3:] == [
        ([100, 110, 120, 100, 110, 120], [108, 118, 128, 108, 118, 128]),
        ([10, 20, 100, 110, 120], [8, 18, 108, 118, 128]),
        ([10, 20, 10, 20], [8, 18, 8, 18]),
    ]
    assert result["intervals"]["mard_percent"]["valid_draws"] == 3


def test_cluster_bootstrap_all_zero_reference_retains_absolute_error_intervals():
    result = metrics.cluster_bootstrap([0, 0], [1, 3], ["a", "b"], seed=9, repetitions=10)
    assert result["intervals"]["mard_percent"] is None
    assert result["intervals"]["mae_mg_dl"]["valid_draws"] == 10


@pytest.mark.parametrize("repetitions,groups", [(1, ["a", "b"]), (10, ["a", "a"])])
def test_cluster_bootstrap_requires_multiple_groups_and_draws(repetitions, groups):
    with pytest.raises(ValueError):
        metrics.cluster_bootstrap([1, 2], [1, 2], groups, seed=1, repetitions=repetitions)


@pytest.mark.parametrize("function", [metrics.group_errors, metrics.cluster_bootstrap])
@pytest.mark.parametrize("reference,prediction,groups", [
    ([10, 20], [10], ["a", "b"]),
    ([10, 20], [10, 20], ["a"]),
    ([10, 20, 30], [10, 20, 30], ["a", "b"]),
    ([[10], [20]], [[10], [20]], [["a"], ["b"]]),
    ([10, np.nan], [10, 20], ["a", "b"]),
])
def test_grouped_metrics_reject_invalid_vectors_before_resampling(function, reference, prediction, groups):
    kwargs = {"seed": 1, "repetitions": 3} if function is metrics.cluster_bootstrap else {}
    with pytest.raises(ValueError):
        function(reference, prediction, groups, **kwargs)
