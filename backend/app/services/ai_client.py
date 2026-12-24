from openai import AsyncOpenAI
from openai.types.chat import ChatCompletionMessageParam
from app.core.config import settings

client = AsyncOpenAI(
    base_url="https://router.huggingface.co/v1",
    api_key = settings.hf_token,
    timeout = 45.0,
    max_retries = 1
)

async def generate_completion(messages:list[ChatCompletionMessageParam])->str:
    response = await client.chat.completions.create(
        response_format = {"type":"json_object"},
        model = settings.sphinx_model,
        messages = messages,
        temperature = 0.7,
        max_tokens= 1000,
    )
    return response.choices[0].message.content or ""
