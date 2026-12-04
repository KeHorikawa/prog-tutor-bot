"""Gemini API の呼び出し。"""

from collections.abc import Iterator

from google import genai
from google.genai import types

# アプリ内の会話履歴の役割名 → Gemini の役割名
_ROLE_MAP = {"user": "user", "assistant": "model"}


def make_client(api_key: str) -> genai.Client:
    return genai.Client(api_key=api_key)


def to_contents(messages: list[dict]) -> list[types.Content]:
    """[{"role": "user"|"assistant", "content": str}, ...] を Gemini の形式に変える。"""
    return [
        types.Content(
            role=_ROLE_MAP[m["role"]],
            parts=[types.Part.from_text(text=m["content"])],
        )
        for m in messages
    ]


def stream_reply(
    client: genai.Client,
    model: str,
    system_prompt: str,
    messages: list[dict],
) -> Iterator[str]:
    """返事を少しずつ(ストリーミングで)返す。"""
    config = types.GenerateContentConfig(
        system_instruction=system_prompt,
        # 小学生とのチャットなので深く考えさせず、速さと料金を優先する
        thinking_config=types.ThinkingConfig(thinking_level=types.ThinkingLevel.LOW),
    )
    for chunk in client.models.generate_content_stream(
        model=model,
        contents=to_contents(messages),
        config=config,
    ):
        if chunk.text:
            yield chunk.text
