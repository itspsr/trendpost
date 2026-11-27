"""Generate encoded editorial artwork with an explicitly selected backend."""

import base64
import os
from typing import Protocol
from urllib.parse import quote

from trendpost.http import key, post


class ImageProvider(Protocol):
    def render(self, prompt: str, model: str) -> bytes: ...


class OpenAIImage:
    def render(self, prompt: str, model: str) -> bytes:
        data = post(
            "https://api.openai.com/v1/images/generations",
            dict(model=model, prompt=prompt, size="1024x1024"),
            {"Authorization": "Bearer " + key("OPENAI_API_KEY")},
        )
        return base64.b64decode(data["data"][0]["b64_json"], validate=True)


class Imagen:
    def render(self, prompt: str, model: str) -> bytes:
        data = post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{quote(model, safe='')}:predict",
            {
                "instances": [{"prompt": prompt}],
                "parameters": {"sampleCount": 1, "aspectRatio": "16:9"},
            },
            {"x-goog-api-key": key("GEMINI_API_KEY")},
        )
        return base64.b64decode(data["predictions"][0]["bytesBase64Encoded"], validate=True)


class LocalDiffusion:
    def render(self, prompt: str, model: str) -> bytes:
        data = post(
            os.getenv("SD_URL", "http://localhost:7860").rstrip("/") + "/sdapi/v1/txt2img",
            dict(prompt=prompt, width=768, height=768, steps=20),
        )
        return base64.b64decode(data["images"][0], validate=True)
