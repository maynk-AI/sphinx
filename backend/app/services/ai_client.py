import asyncio
import contextvars
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import TypeVar

from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AsyncOpenAI,
)
from openai.types.chat import ChatCompletionMessageParam
from pydantic import BaseModel, ValidationError
from app.core.config import settings

logger = logging.getLogger(__name__)
ModelT = TypeVar("ModelT", bound=BaseModel)
OPERATION_TIMEOUT_SECONDS = 100.0
PRIMARY_RETRY_DELAYS = (2.0, 5.0, 10.0)
FALLBACK_RETRY_DELAYS = (2.0,)


@dataclass
class _OperationState:
    attempt: int = 0
    model: str = ""


_operation_state: contextvars.ContextVar[_OperationState | None] = contextvars.ContextVar(
    "gemini_operation_state",
    default=None,
)

def _create_client() -> AsyncOpenAI:
    # A new client per request, so no connection is reused across event loops.
    return AsyncOpenAI(
        base_url=settings.gemini_base_url,
        api_key=settings.gemini_api_key,
        timeout=10.0,
        max_retries=0,
    )


def _retry_status(error: Exception) -> tuple[bool, str]:
    if isinstance(error, APITimeoutError):
        return True, "timeout"
    if isinstance(error, APIConnectionError):
        return True, "connection_error"
    if isinstance(error, APIStatusError):
        status = error.status_code
        return status == 408 or status == 429 or status >= 500, str(status)
    return False, "unknown"


def _retry_after_seconds(error: Exception) -> float | None:
    response = getattr(error, "response", None)
    headers = getattr(response, "headers", None)
    if headers is None:
        return None
    value = headers.get("retry-after")
    if value is None:
        return None
    try:
        return max(0.0, float(value))
    except (TypeError, ValueError):
        try:
            retry_at = parsedate_to_datetime(value)
            if retry_at.tzinfo is None:
                retry_at = retry_at.replace(tzinfo=timezone.utc)
            return max(0.0, (retry_at - datetime.now(timezone.utc)).total_seconds())
        except (TypeError, ValueError, OverflowError):
            return None


async def _request_model(
    messages: list[ChatCompletionMessageParam],
    model: str,
    state: _OperationState,
    retry_delays: tuple[float, ...],
) -> str:
    last_error: Exception | None = None
    max_attempts = len(retry_delays) + 1

    for request_index in range(max_attempts):
        state.attempt += 1
        state.model = model
        try:
            async with _create_client() as client:
                response = await client.chat.completions.create(
                    response_format={"type": "json_object"},
                    model=model,
                    messages=messages,
                    temperature=0.7,
                    max_tokens=1000,
                )
            return response.choices[0].message.content or ""
        except (APIStatusError, APITimeoutError, APIConnectionError) as exc:
            retryable, status = _retry_status(exc)
            logger.warning(
                "Gemini model=%s attempt=%s status=%s",
                model,
                state.attempt,
                status,
            )
            if not retryable:
                raise
            last_error = exc
            if request_index >= len(retry_delays):
                break
            delay = retry_delays[request_index]
            retry_after = _retry_after_seconds(exc)
            if retry_after is not None:
                delay = max(delay, retry_after)
            await asyncio.sleep(delay)

    assert last_error is not None
    raise last_error


async def _generate_with_fallback(
    messages: list[ChatCompletionMessageParam],
    state: _OperationState,
) -> str:
    primary_model = settings.gemini_model
    primary_error: APIStatusError | APITimeoutError | APIConnectionError | None = None
    try:
        return await _request_model(messages, primary_model, state, PRIMARY_RETRY_DELAYS)
    except (APIStatusError, APITimeoutError, APIConnectionError) as exc:
        if not _retry_status(exc)[0]:
            raise
        primary_error = exc

    fallback_model = settings.gemini_fallback_model
    if not fallback_model or fallback_model == primary_model:
        assert primary_error is not None
        raise primary_error

    try:
        return await _request_model(messages, fallback_model, state, FALLBACK_RETRY_DELAYS)
    except (APIStatusError, APITimeoutError, APIConnectionError) as fallback_error:
        raise fallback_error from primary_error


async def generate_completion(messages: list[ChatCompletionMessageParam]) -> str:
    state = _operation_state.get()
    if state is not None:
        return await _generate_with_fallback(messages, state)

    state = _OperationState()
    token = _operation_state.set(state)
    try:
        async with asyncio.timeout(OPERATION_TIMEOUT_SECONDS):
            return await _generate_with_fallback(messages, state)
    except TimeoutError:
        logger.warning("Gemini model=%s attempt=%s status=operation_timeout", state.model, state.attempt)
        raise
    finally:
        _operation_state.reset(token)


async def generate_validated_completion(
    messages: list[ChatCompletionMessageParam],
    model: type[ModelT],
) -> ModelT:
    state = _OperationState()
    token = _operation_state.set(state)
    try:
        async with asyncio.timeout(OPERATION_TIMEOUT_SECONDS):
            for validation_attempt in range(2):
                response = await generate_completion(messages)
                try:
                    return model.model_validate_json(response)
                except ValidationError:
                    logger.warning(
                        "Gemini model=%s attempt=%s status=invalid_json",
                        state.model,
                        state.attempt,
                    )
                    if validation_attempt == 1:
                        break
            raise ValueError(f"Gemini response failed {model.__name__} validation after retry")
    except TimeoutError:
        logger.warning("Gemini model=%s attempt=%s status=operation_timeout", state.model, state.attempt)
        raise
    finally:
        _operation_state.reset(token)
