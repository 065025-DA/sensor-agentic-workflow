"""Strategy evidence and fallback tests."""
import numpy as np
import pandas as pd
import pytest
import config
from src.strategy import rule_recommendation, thread_evidence

@pytest.mark.parametrize("periodicity,corr,expected", [
    (0.20, 0.1, "fft"), (0.01, 0.50, "fft"), (0.01, -0.75, "fft"),
    (0.05, 0.10, "zscore"), (0.19, 0.49, "zscore"),
])
def test_rule(periodicity, corr, expected):
    assert rule_recommendation({"periodicity": periodicity, "speed_dependence": corr})[0] == expected

def test_thread_evidence():
    data = {"rpm_mean": [1000, 1200, 1400, 1600]}
    for sensor in config.VIBRATION_COLUMNS:
        data[f"{sensor}_rms"] = [1, 2, 3, 4]
        data[f"{sensor}_periodicity"] = [0.1, 0.2, 0.3, 0.4]
    evidence = thread_evidence(pd.DataFrame(data))
    assert set(evidence) == set(config.VIBRATION_COLUMNS)
    for item in evidence.values():
        assert item["periodicity"] == pytest.approx(0.25)
        assert item["speed_dependence"] == pytest.approx(1.0)

def test_constant_rms():
    data = {"rpm_mean": [1000, 1200, 1400]}
    for sensor in config.VIBRATION_COLUMNS:
        data[f"{sensor}_rms"] = [1, 1, 1]
        data[f"{sensor}_periodicity"] = [0.01, 0.02, 0.03]
    with np.errstate(divide="ignore", invalid="ignore"):
        evidence = thread_evidence(pd.DataFrame(data))
    assert all(item["speed_dependence"] == 0 for item in evidence.values())
