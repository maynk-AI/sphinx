import logging
from typing import TypeVar

from openai import (
    APIError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    AsyncOpenAI,
    BadRequestError,
    NotFoundError,
    RateLimitError,
)
from openai.types.chat import ChatCompletionMessageParam
from pydantic import BaseModel, ValidationError
from app.core.config import settings

logger = logging.getLogger(__name__)
ModelT = TypeVar("ModelT", bound=BaseModel)

client = AsyncOpenAI(
    base_url=settings.gemini_base_url,
    api_key=settings.gemini_api_key,
    timeout=45.0,
    max_retries=1,
)

async def generate_completion(messages:list[ChatCompletionMessageParam])->str:
    try:
        response = await client.chat.completions.create(
            response_format={"type": "json_object"},
            model=settings.gemini_model,
            messages=messages,
            temperature=0.7,
            max_tokens=1000,
        )
    except AuthenticationError:
        logger.error("Gemini authentication failed; check GEMINI_API_KEY")
        raise
    except RateLimitError:
        logger.error("Gemini quota/rate limit exhausted (HTTP 429)")
        raise
    except APITimeoutError:
        logger.error("Gemini request timed out after retries")
        raise
    except NotFoundError:
        logger.error("Gemini model was not found; check GEMINI_MODEL")
        raise
    except BadRequestError:
        logger.error("Gemini rejected the request (HTTP 400); check GEMINI_MODEL and request compatibility")
        raise
    except APIStatusError as exc:
        logger.error("Gemini API returned HTTP %s", exc.status_code)
        raise
    except APIError as exc:
        logger.error("Gemini API request failed (%s)", type(exc).__name__)
        raise
    return response.choices[0].message.content or ""


async def generate_validated_completion(
    messages: list[ChatCompletionMessageParam],
    model: type[ModelT],
) -> ModelT:
    for attempt in range(2):
        response = await generate_completion(messages)
        try:
            return model.model_validate_json(response)
        except ValidationError:
            if attempt == 0:
                logger.warning("Gemini response failed %s validation; retrying once", model.__name__)

    raise ValueError(f"Gemini response failed {model.__name__} validation after retry")
