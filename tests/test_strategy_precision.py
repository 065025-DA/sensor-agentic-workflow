import pandas as pd
import pytest

import config
from src import strategy


def baseline(periodicity=0.1999, rpm=(1000, 1200, 1400)):
    columns = {"rpm_mean": rpm}
    for sensor in config.VIBRATION_COLUMNS:
        columns[f"{sensor}_rms"] = [1, 2, 1]
        columns[f"{sensor}_periodicity"] = [periodicity] * 3
    return pd.DataFrame(columns)


@pytest.mark.parametrize("periodicity,expected", [(0.1999, "zscore"), (0.2, "fft"), (0.2001, "fft")])
def test_periodicity_threshold_uses_unrounded_evidence(monkeypatch, periodicity, expected):
    monkeypatch.setattr(config, "PERIODICITY_THRESHOLD", 0.2)
    evidence = strategy.thread_evidence(baseline(periodicity))["Vibration_1"]
    assert evidence["periodicity"] == periodicity
    assert strategy.rule_recommendation(evidence)[0] == expected


def test_constant_rpm_uses_periodicity_alone(monkeypatch):
    monkeypatch.setattr(config, "PERIODICITY_THRESHOLD", 0.2)
    evidence = strategy.thread_evidence(baseline(0.2, (1000, 1000, 1000)))["Vibration_1"]
    assert evidence["pair_count"] == 3
    assert evidence["correlation_defined"] is False
    assert evidence["speed_dependence"] == 0
    assert strategy.rule_recommendation(evidence)[0] == "fft"


@pytest.mark.parametrize("value", [float("nan"), float("inf"), 1.01])
def test_corrupt_baseline_cannot_choose_a_method(value):
    with pytest.raises(ValueError, match="periodicity"):
        strategy.thread_evidence(baseline(value))


def test_empty_baseline_is_rejected():
    with pytest.raises(ValueError, match="empty"):
        strategy.thread_evidence(baseline().iloc[:0])



def test_boolean_rpm_is_not_a_measurement():
    with pytest.raises(ValueError, match="rpm_mean"):
        strategy.thread_evidence(baseline(rpm=(True, False, True)))
