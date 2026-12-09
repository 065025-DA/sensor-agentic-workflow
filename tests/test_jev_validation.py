from unittest.mock import Mock

import pytest
import requests

from src import jev_client


@pytest.mark.parametrize("payload", [
    [], {"answers": {}}, {"answers": {"method": []}},
    {"answers": {"method": {"choice": "rms"}}},
    {"answers": {"method": {"choice": "fft", "probabilities": {"fft": True}}}},
    {"answers": {"method": {"probabilities": {"fft": float("nan")}}}},
    {"answers": {"method": {"probabilities": {"fft": 1.1}}}},
])
def test_strategy_rejects_malformed_answers(monkeypatch, payload):
    monkeypatch.setattr(jev_client.requests, "post", Mock(return_value=Mock(
        json=Mock(return_value=payload),
    )))
    assert jev_client.ask("state", jev_client.strategy_question()) is None


@pytest.mark.parametrize("key,invalid", [
    ("unbalanced", {"noul": True}), ("unbalanced", {"noul": {"false": 0.1}}),
    ("operating_state", {"choice": "unknown"}), ("severity", {"score": 2.5}),
    ("severity", {"score": 5}), ("severity", {"probabilities": {"-1": 1}}),
])
def test_health_answers_are_validated_as_a_group(monkeypatch, key, invalid):
    answers = {
        "operating_state": {"choice": "low_speed"},
        "unbalanced": {"noul": {"true": "0.9", "false": 0.1}},
        "severity": {"probabilities": {"3": 1}},
    }
    response = Mock(json=Mock(return_value={"answers": answers}))
    monkeypatch.setattr(jev_client.requests, "post", Mock(return_value=response))
    questions = jev_client.health_questions(["low_speed"])
    assert jev_client.ask("state", questions) == answers
    answers[key] = invalid
    assert jev_client.ask("state", questions) is None


@pytest.mark.parametrize("error,reason", [
    (requests.Timeout(), "timeout"),
    (requests.ConnectionError(), "network_error"),
    (requests.HTTPError(), "http_error"),
])
def test_transport_status_is_classified(monkeypatch, error, reason):
    monkeypatch.setattr(jev_client.requests, "post", Mock(side_effect=error))
    assert jev_client.ask_with_status("state", jev_client.strategy_question()) == (None, reason)


def test_bad_json_and_invalid_availability(monkeypatch):
    response = Mock(json=Mock(side_effect=ValueError))
    monkeypatch.setattr(jev_client.requests, "post", Mock(return_value=response))
    assert jev_client.ask_with_status("state", jev_client.strategy_question()) == (None, "invalid_response")
    response.json.side_effect = None
    response.json.return_value = {"answers": {"running": {"noul": float("inf")}}}
    assert not jev_client.is_available()
