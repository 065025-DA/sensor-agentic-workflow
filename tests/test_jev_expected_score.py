"""Regression for Ollama's documented expected-level score format."""
from unittest.mock import Mock
import pytest
from src import jev_client

@pytest.mark.parametrize("score,probabilities,valid", [
    (2.9, {"2": 0.1, "3": 0.9}, True),
    (2.9, {}, False),
    (2.9, {"2": 0.5, "3": 0.5}, False),
    (4.1, {"4": 1.0}, False),
    (2.9, {"2": 0.1, "3": 0.8}, False),
    (float("nan"), {"3": 1.0}, False),
    (2.9, {"2": 0.1, "3": 0.9, "5": 0.0}, False),
])
def test_expected_level(monkeypatch, score, probabilities, valid):
    answers = {"operating_state": {"choice": "high_speed"},
               "unbalanced": {"noul": 0.95},
               "severity": {"score": score, "probabilities": probabilities}}
    monkeypatch.setattr(jev_client.requests, "post", Mock(return_value=Mock(
        json=Mock(return_value={"answers": answers}))))
    result, error = jev_client.ask_with_status("state", jev_client.health_questions(["low_speed", "high_speed"]))
    if valid:
        assert error is None
        assert jev_client.read_score(result["severity"])[0] == 3
    else:
        assert result is None and error == "invalid_response"
