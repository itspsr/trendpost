"""Adapters expose a single JSON-text completion contract."""

import os
from typing import Protocol
from urllib.parse import quote

from trendpost.http import key, post


class Provider(Protocol):
    def complete(self, prompt: str, model: str) -> str: ...


class OpenAI:
    def complete(self, prompt: str, model: str) -> str:
        r = post(
            "https://api.openai.com/v1/chat/completions",
            dict(
                model=model,
                messages=[dict(role="user", content=prompt)],
                response_format={"type": "json_object"},
            ),
            {"Authorization": "Bearer " + key("OPENAI_API_KEY")},
        )
        return r["choices"][0]["message"]["content"]


class Gemini:
    def complete(self, prompt: str, model: str) -> str:
        r = post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{quote(model, safe='')}:generateContent",
            {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"responseMimeType": "application/json"},
            },
            {"x-goog-api-key": key("GEMINI_API_KEY")},
        )
        return r["candidates"][0]["content"]["parts"][0]["text"]


class Anthropic:
    def complete(self, prompt: str, model: str) -> str:
        r = post(
            "https://api.anthropic.com/v1/messages",
            dict(model=model, max_tokens=1200, messages=[dict(role="user", content=prompt)]),
            {"x-api-key": key("ANTHROPIC_API_KEY"), "anthropic-version": "2023-06-01"},
        )
        return r["content"][0]["text"]


class Ollama:
    def complete(self, prompt: str, model: str) -> str:
        r = post(
            os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/") + "/api/generate",
            dict(model=model, prompt=prompt, format="json", stream=False),
        )
        return r["response"]


def provider(name: str) -> Provider:
    return {"openai": OpenAI, "gemini": Gemini, "anthropic": Anthropic, "ollama": Ollama}[name]()
