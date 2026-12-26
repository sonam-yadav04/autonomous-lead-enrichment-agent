import json
from typing import Any
from groq import Groq, GroqError, RateLimitError
from pydantic import ValidationError
from app.config import GROQ_API_KEY, GROQ_MODEL
from app.extraction.prompts import (
    SYSTEM_PROMPT,
    build_extraction_prompt,
    confidence_score,
)
from app.extraction.schemas import CompanyIntelligence
from app.utils.logger import get_logger

logger = get_logger(__name__)


def extract_company_intelligence(
    cleaned_text: str,
) -> tuple[CompanyIntelligence | None, Any]:
    """Extract and validate company intelligence along with Groq usage metadata."""
    if not cleaned_text or not cleaned_text.strip():
        logger.warning("Skipping LLM extraction because cleaned_text is empty.")
        return None, None

    if not GROQ_API_KEY:
        logger.error("GROQ_API_KEY is missing. Set it in your .env file.")
        return None, None

    client = Groq(api_key=GROQ_API_KEY,max_retries=5, timeout=60)
    user_prompt = build_extraction_prompt(cleaned_text)

    try:
        logger.info("Sending extraction request to Groq model: %s", GROQ_MODEL)
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.0,
        )
    except RateLimitError as exc:
        logger.error("Groq rate limit still hit after retries: %s", exc)
        return None, None    
    except GroqError as exc:
        logger.error("Groq API error during extraction: %s", exc)
        return None, None

    usage = getattr(response, "usage", None)
    raw_content = response.choices[0].message.content if response.choices else None
    if not raw_content:
        logger.error("Groq returned an empty response.")
        return None, usage

    try:
        parsed_data = json.loads(raw_content)
    except json.JSONDecodeError as exc:
        logger.error("Failed to parse Groq response as JSON: %s", exc)
        return None, usage

    if not isinstance(parsed_data, dict):
        logger.error("Expected a JSON object from Groq, got %s.", type(parsed_data).__name__)
        return None, usage

    # Compute confidence score from the extracted fields before Pydantic validation.
    parsed_data["confidence_score"] = confidence_score(parsed_data)

    try:
        intelligence = CompanyIntelligence.model_validate(parsed_data)
    except ValidationError as exc:
        logger.error("Pydantic validation failed for extracted data: %s", exc)
        return None, usage

    logger.info(
        "Successfully extracted intelligence (confidence_score=%.2f)",
        intelligence.confidence_score,
    )
    return intelligence, usage
