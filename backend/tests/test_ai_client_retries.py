import asyncio
import time
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, call, patch

from openai import APIStatusError, APITimeoutError
from pydantic import BaseModel

from app.core.config import settings
from app.services import ai_client


class SyntheticStatusError(APIStatusError):
    def __init__(self, status_code: int, retry_after: str | None = None):
        Exception.__init__(self, "synthetic status error")
        self.status_code = status_code
        self.response = SimpleNamespace(
            headers={"retry-after": retry_after} if retry_after is not None else {},
        )


def synthetic_response(content: str = '{"ok":true}'):
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=content))],
    )


class FakeAsyncClient:
    def __init__(self, completion):
        self.chat = SimpleNamespace(
            completions=SimpleNamespace(create=completion)
        )

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False


class GeminiRetryTests(unittest.IsolatedAsyncioTestCase):
    async def test_sdk_retries_are_disabled(self):
        with patch.object(ai_client, "AsyncOpenAI") as sdk:
            ai_client._create_client()

        self.assertEqual(sdk.call_args.kwargs["max_retries"], 0)

    async def test_503_retries_with_primary_backoff_then_succeeds(self):
        completion = AsyncMock(
            side_effect=[SyntheticStatusError(503), synthetic_response()]
        )
        sleep = AsyncMock()

        with (
            patch.object(ai_client, "_create_client",
                         side_effect=lambda: FakeAsyncClient(completion)),
            patch.object(ai_client.asyncio, "sleep", sleep),
        ):
            result = await ai_client.generate_completion([])

        self.assertEqual(result, '{"ok":true}')
        self.assertEqual(completion.await_count, 2)
        self.assertEqual(sleep.await_args_list, [call(2.0)])
        self.assertEqual(
            completion.await_args_list[0].kwargs["model"],
            settings.gemini_model,
        )

    async def test_429_respects_retry_after(self):
        completion = AsyncMock(
            side_effect=[
                SyntheticStatusError(429, "8"),
                synthetic_response(),
            ]
        )
        sleep = AsyncMock()

        with (
            patch.object(ai_client, "_create_client",
                         side_effect=lambda: FakeAsyncClient(completion)),
            patch.object(ai_client.asyncio, "sleep", sleep),
        ):
            await ai_client.generate_completion([])

        self.assertEqual(sleep.await_args_list, [call(8.0)])
        self.assertEqual(completion.await_count, 2)

    async def test_timeouts_retry_primary_then_try_fallback(self):
        timeout_error = APITimeoutError(
            request=SimpleNamespace(headers={})
        )
        completion = AsyncMock(
            side_effect=[
                timeout_error,
                timeout_error,
                timeout_error,
                timeout_error,
                synthetic_response(),
            ]
        )
        sleep = AsyncMock()

        with (
            patch.object(ai_client, "_create_client",
                         side_effect=lambda: FakeAsyncClient(completion)),
            patch.object(ai_client.asyncio, "sleep", sleep),
        ):
            result = await ai_client.generate_completion([])

        self.assertEqual(result, '{"ok":true}')
        self.assertEqual(completion.await_count, 5)
        self.assertEqual(
            sleep.await_args_list,
            [call(2.0), call(5.0), call(10.0)],
        )
        models = [
            item.kwargs["model"]
            for item in completion.await_args_list
        ]
        self.assertEqual(
            models,
            [settings.gemini_model] * 4
            + [settings.gemini_fallback_model],
        )

    async def test_400_does_not_retry_or_fallback(self):
        completion = AsyncMock(
            side_effect=SyntheticStatusError(400)
        )
        sleep = AsyncMock()

        with (
            patch.object(ai_client, "_create_client",
                         side_effect=lambda: FakeAsyncClient(completion)),
            patch.object(ai_client.asyncio, "sleep", sleep),
            self.assertLogs(ai_client.logger, level="WARNING"),
        ):
            with self.assertRaises(SyntheticStatusError):
                await ai_client.generate_completion([])

        self.assertEqual(completion.await_count, 1)
        sleep.assert_not_awaited()

    async def test_operation_deadline_includes_invalid_json_retry(self):
        class Result(BaseModel):
            value: str

        async def completion(**kwargs):
            if completion.await_count == 1:
                return synthetic_response("not json")
            await asyncio.sleep(1)

        completion = AsyncMock(side_effect=completion)
        started = time.perf_counter()

        with (
            patch.object(ai_client, "_create_client",
                         side_effect=lambda: FakeAsyncClient(completion)),
            patch.object(ai_client, "OPERATION_TIMEOUT_SECONDS", 0.02),
            self.assertLogs(ai_client.logger, level="WARNING"),
        ):
            with self.assertRaises(TimeoutError):
                await ai_client.generate_validated_completion([], Result)

        self.assertEqual(completion.await_count, 2)
        self.assertLess(time.perf_counter() - started, 0.5)


if __name__ == "__main__":
    unittest.main()
