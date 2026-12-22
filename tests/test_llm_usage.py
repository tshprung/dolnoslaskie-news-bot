import logging
from types import SimpleNamespace
from unittest.mock import MagicMock

from llm_util import complete, model_for


def test_completion_logs_reported_token_usage_and_preserves_response(caplog):
    response = SimpleNamespace(usage=SimpleNamespace(prompt_tokens=100, completion_tokens=20, total_tokens=120))
    client = MagicMock()
    client.chat.completions.create.return_value = response
    with caplog.at_level(logging.INFO):
        assert complete(client, 'digest_selection', model='example-model', messages=[]) is response
    assert 'stage=digest_selection' in caplog.text
    assert 'total_tokens=120' in caplog.text


def test_model_routing_and_reasoning_budget(monkeypatch):
    for key in ("NEWS_EDITOR_MODEL", "NEWS_TEXT_MODEL", "NEWS_NOVELTY_MODEL"):
        monkeypatch.delenv(key, raising=False)
    client = MagicMock()
    for stage in ("digest_selection", "digest_novelty"):
        complete(client, stage, max_completion_tokens=180)
        params = client.chat.completions.create.call_args.kwargs
        assert params["model"] == "gpt-6.2-sol"
        assert params["reasoning_effort"] == "low"
        assert params["max_completion_tokens"] > 180
    for stage in ("classify", "summarize", "rewrite", "digest_headline", "incident_verification"):
        assert model_for(stage) == "gpt-6-luna"
    monkeypatch.setenv("NEWS_NOVELTY_MODEL", "gpt-6-luna")
    complete(client, "digest_novelty", max_completion_tokens=1500)
    params = client.chat.completions.create.call_args.kwargs
    assert params["reasoning_effort"] == "none"
    assert params["max_completion_tokens"] == 1500
