""" LLM token usage tracker """
from typing import Any
from app.utils.logger import get_logger

logger = get_logger(__name__)

def track_token_usage(usage: Any) -> dict[str, int]:
    """Extract, sum, and log prompt, completion, and total tokens from Groq usage."""
    if usage is None:
        logger.warning("No token usage metadata found in Groq response.")
        return {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}

    if isinstance(usage, dict):
        prompt_tokens = int(usage.get("prompt_tokens") or 0)
        completion_tokens = int(usage.get("completion_tokens") or 0)
    else:
        prompt_tokens = int(getattr(usage, "prompt_tokens", 0) or 0)
        completion_tokens = int(getattr(usage, "completion_tokens", 0) or 0)

    total_tokens = prompt_tokens + completion_tokens

    logger.info(
        "LLM token usage | prompt=%d | completion=%d | total=%d",
        prompt_tokens,
        completion_tokens,
        total_tokens,
    )

    return {
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens,
    }
