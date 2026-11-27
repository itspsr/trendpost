"""Render a bundled-font card or a bounded, reviewable generated illustration."""

import base64
import logging
import re
from functools import lru_cache
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

from trendpost.collectors.base import Item
from trendpost.config import Settings
from trendpost.http import key, post

from .providers import Imagen, LocalDiffusion, OpenAIImage


def font(text: str, size: int) -> ImageFont.FreeTypeFont:
    name = "NotoSansDevanagari" if re.search(r"[\u0900-\u097f]", text) else "NotoSans"
    return load_font(name, size)


@lru_cache(maxsize=12)
def load_font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(Path(__file__).parent / "fonts" / (name + "-Regular.ttf")), size)


def lettering(
    draw: ImageDraw.ImageDraw, text: str, size: int, y: int | None = None, color: str = "white"
) -> float:
    x = 64.0
    for run in re.findall(r"[\u0900-\u097f\u200c\u200d]+|[^\u0900-\u097f\u200c\u200d]+", text):
        face = font(run, size)
        if y is not None:
            draw.text((x, y), run, font=face, fill=color, anchor="ls")
        x += draw.textlength(run, font=face)
    return x - 64


def card(title: str, brand: str) -> tuple[Image.Image, str]:
    image = Image.new("RGB", (1200, 675))
    draw = ImageDraw.Draw(image)
    for y in range(675):
        draw.line((0, y, 1200, y), fill=(16 + y // 40, 33 + y // 24, 58 + y // 18))
    draw.rectangle((64, 72, 145, 80), fill="#5ae0c2")
    lettering(draw, brand, 32, 140, "#9ae5d2")
    lines = [""]
    clipped = False
    for word in title.split():
        trial = (lines[-1] + " " + word).strip()
        if lettering(draw, trial, 48) <= 1060:
            lines[-1] = trial
        elif len(lines) < 4 and lettering(draw, word, 48) <= 1060:
            lines.append(word)
        else:
            clipped = True
            break
    if clipped:
        tail = lines[-1] or title[:30]
        while tail and lettering(draw, tail + "…", 48) > 1060:
            tail = tail[:-1]
        lines[-1] = tail + "…"
    for j, line in enumerate(lines):
        lettering(draw, line, 48, 260 + j * 80)
    return (
        image,
        f"{brand} card with a dark blue gradient and mint accent. Headline: “{' '.join(lines)}”",
    )


def alt(text: str) -> str:
    clean = re.sub(r"^image of\s+", "", " ".join(text.split()), flags=re.I)
    return clean if len(clean) < 420 else clean[:418].rsplit(" ", 1)[0] + "…"


def render(item: Item, s: Settings, path: Path) -> tuple[str, str]:
    kind = s.image
    if kind != "card":
        try:
            prompt = f"{s.style}. Abstract symbolic illustration about this topic: {item.title}. Context: {item.summary[:350]}. No people, faces, logos, trademarks or text. No photorealism or depiction of an actual event."
            provider = {"openai": OpenAIImage, "imagen": Imagen, "local": LocalDiffusion}[kind]()
            raw = provider.render(prompt, s.image_models.get(kind, ""))
            with Image.open(BytesIO(raw)) as original:
                size = (1024, 1024) if original.width == original.height else (1200, 675)
                img = ImageOps.fit(original.convert("RGB"), size)
            description = f"Symbolic illustration on the topic “{item.title}”."
            if s.label_ai:
                d = ImageDraw.Draw(img)
                d.rectangle((12, img.height - 48, 226, img.height - 10), fill="#14202f")
                d.text((22, img.height - 44), "AI-generated image", font=font("", 20), fill="white")
                description += " Label reads “AI-generated image”."
        except Exception as exc:
            logging.warning(
                "Image provider unavailable (%s). Rendering news card.", type(exc).__name__
            )
            kind = "card"
    if kind == "card":
        img, description = card(item.title, s.brand)
    img.save(path, "JPEG", quality=88, optimize=True)
    if kind != "card" and s.vision_model:
        try:
            uri = "data:image/jpeg;base64," + base64.b64encode(path.read_bytes()).decode()
            content = [
                {
                    "type": "text",
                    "text": "Describe the visible image factually in under 420 characters. Include visible label. No identification or speculation.",
                },
                {"type": "image_url", "image_url": {"url": uri}},
            ]
            r = post(
                "https://api.openai.com/v1/chat/completions",
                dict(model=s.vision_model, messages=[dict(role="user", content=content)]),
                {"Authorization": "Bearer " + key("OPENAI_API_KEY")},
            )
            description = r["choices"][0]["message"]["content"].strip() or description
        except Exception:
            logging.warning("Vision unavailable. Review topic-based alt text.")
    return alt(description), kind
