
import numpy as np
import pytest

from energicast.metrics import evaluate_predictions


def test_perfect_predictions():
    y_true = [100, 200, 300]
    y_pred = [100, 200, 300]

    result = evaluate_predictions(y_true, y_pred)

    assert result["mae"] == 0
    assert result["rmse"] == 0
    assert result["r2"] == 1
    assert result["mape"] == 0


def test_known_metrics():
    y_true = [100, 200, 300]
    y_pred = [110, 190, 310]

    result = evaluate_predictions(y_true, y_pred)

    assert result["mae"] == pytest.approx(10)
    assert result["rmse"] == pytest.approx(10)
    assert result["r2"] == pytest.approx(0.985)
    assert result["mape"] == pytest.approx(6.111111)


def test_mape_with_zero():
    result = evaluate_predictions(
        [0, 100, 200],
        [10, 110, 180],
    )

    assert result["mape"] == pytest.approx(10)


def test_mape_all_zeros():
    result = evaluate_predictions(
        [0, 0, 0],
        [10, 20, 30],
    )

    assert result["mape"] is None


def test_different_lengths():
    with pytest.raises(ValueError):
        evaluate_predictions(
            [100, 200, 300],
            [100, 200],
        )


def test_empty_arrays():
    with pytest.raises(ValueError):
        evaluate_predictions([], [])


def test_single_observation():
    with pytest.raises(ValueError):
        evaluate_predictions([100], [110])


def test_invalid_dimensions():
    with pytest.raises(ValueError):
        evaluate_predictions(
            [[100, 200]],
            [[110, 190]],
        )


@pytest.mark.parametrize("value", [np.nan, np.inf, -np.inf])
def test_invalid_actual_values(value):
    with pytest.raises(ValueError):
        evaluate_predictions(
            [100, value, 300],
            [100, 200, 300],
        )


@pytest.mark.parametrize("value", [np.nan, np.inf, -np.inf])
def test_invalid_predictions(value):
    with pytest.raises(ValueError):
        evaluate_predictions(
            [100, 200, 300],
            [100, value, 300],
        )
