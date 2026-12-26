from app.utils.logger import get_logger

logger = get_logger(__name__)

INPUT_PRICE_PER_MILLION = 0.33
OUTPUT_PRICE_PER_MILLION = 0.71

def _read(usage, key: str) -> int:
    """Read a token count from a dict or an SDK usage object."""
    value = usage.get(key) if isinstance(usage, dict) else getattr(usage, key, None)
    return value or 0

def estimate_cost(prompt_tokens: int, completion_tokens: int) -> float:
    """Estimated cost in USD."""
    return (
        prompt_tokens * INPUT_PRICE_PER_MILLION
        + completion_tokens * OUTPUT_PRICE_PER_MILLION
    ) / 1_000_000

def track_token_usage(usage, domain: str = "unknown") -> float:
    """Log token usage for one domain and return its estimated cost."""
    prompt = _read(usage, "prompt_tokens")
    completion = _read(usage, "completion_tokens")
    cost = estimate_cost(prompt, completion)
    logger.info(
        "LLM usage for %s | prompt=%d | completion=%d | total=%d | est_cost=$%.6f",
        domain, prompt, completion, prompt + completion, cost,
    )
    return cost