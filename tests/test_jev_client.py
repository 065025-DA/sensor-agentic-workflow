"""Mocked Jev tests; no live server required."""
from unittest.mock import Mock
import pytest
import requests
from src import jev_client

def test_choice():
    choice, probs = jev_client.read_choice({"probabilities": {"fft": 0.8, "zscore": 0.2}})
    assert choice == "fft"
    assert probs == {"fft": 0.8, "zscore": 0.2}

def test_noul():
    assert jev_client.read_noul({"noul": {"true": 0.9, "false": 0.1}}) == pytest.approx(0.9)
    assert jev_client.read_noul({"probability": 0.3}) == pytest.approx(0.3)

def test_score():
    index, probs = jev_client.read_score({"probabilities": {"2": 0.1, "3": 0.9}})
    assert index == 3
    assert probs[3] == pytest.approx(0.9)

def test_ask_success(monkeypatch):
    response = Mock()
    response.json.return_value = {"answers": {"method": {"choice": "fft"}}}
    post = Mock(return_value=response)
    monkeypatch.setattr(jev_client.requests, "post", post)
    questions = jev_client.strategy_question()
    assert jev_client.ask("Periodic signal", questions) == {"method": {"choice": "fft"}}
    assert post.call_args.kwargs["json"]["questions"] == questions
    assert post.call_args.args[0].endswith("/v1/systemone")

def test_missing_model(monkeypatch):
    response = Mock()
    response.raise_for_status.side_effect = requests.HTTPError("model not found")
    monkeypatch.setattr(jev_client.requests, "post", Mock(return_value=response))
    assert jev_client.ask("Test", {}) is None

def test_connection_failure(monkeypatch):
    monkeypatch.setattr(jev_client.requests, "post", Mock(side_effect=requests.ConnectionError()))
    assert jev_client.ask("Test", {}) is None
