"""Log actual token usage without logging article bodies or API credentials."""
import logging
import os

log = logging.getLogger(__name__)


def model_for(stage):
    if stage in ("digest_selection", "digest_novelty"):
        editor = os.getenv("NEWS_EDITOR_MODEL") or "gpt-6.2-sol"
        if stage == "digest_novelty":
            return os.getenv("NEWS_NOVELTY_MODEL") or editor
        return editor
    return os.getenv("NEWS_TEXT_MODEL") or "gpt-6-luna"


def complete(client, stage, **kwargs):
    kwargs.setdefault("model", model_for(stage))
    if kwargs["model"].startswith("gpt-6-luna"):
        kwargs.setdefault("reasoning_effort", "none")
    else:
        kwargs.setdefault("reasoning_effort", "low")
        # Reasoning tokens count against the same limit as the JSON response.
        if "max_completion_tokens" in kwargs:
            kwargs["max_completion_tokens"] += 3000
    response = client.chat.completions.create(**kwargs)
    usage = getattr(response, "usage", None)
    if usage is not None:
        log.info(
            "OpenAI usage: stage=%s model=%s prompt_tokens=%s completion_tokens=%s total_tokens=%s",
            stage, kwargs.get("model"), getattr(usage, "prompt_tokens", None),
            getattr(usage, "completion_tokens", None), getattr(usage, "total_tokens", None),
        )
    return response
