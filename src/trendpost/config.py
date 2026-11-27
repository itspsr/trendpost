"""Validated application configuration. Relative paths use the launch directory."""

from pathlib import Path
from typing import Literal

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field, NonNegativeFloat, model_validator


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_assignment=True)
    region: Literal["IN", "US", "global"] = "IN"
    niches: list[str] = Field(default_factory=lambda: ["tech", "education"])
    queries: list[str] = Field(default_factory=list)
    subreddits: list[str] = Field(default_factory=list)
    safe_mode: bool = True
    weights: dict[str, NonNegativeFloat] = Field(
        default_factory=lambda: dict(recency=0.35, sources=0.30, popularity=0.20, niche=0.15)
    )
    tone: Literal["informative", "witty", "professional", "Hinglish"] = "informative"
    language: Literal["English", "Hindi", "Hinglish"] = "English"
    persona: str = ""
    writer: Literal["template", "openai", "gemini", "anthropic", "ollama"] = "template"
    models: dict[str, str] = Field(
        default_factory=lambda: dict(
            openai="gpt-4.1-mini",
            gemini="gemini-2.5-flash",
            anthropic="claude-sonnet-4-6",
            ollama="llama3.2",
        )
    )
    image: Literal["card", "openai", "imagen", "local"] = "card"
    image_models: dict[str, str] = Field(
        default_factory=lambda: dict(openai="gpt-image-1", imagen="imagen-4.0-generate-001")
    )
    style: str = "flat geometric editorial illustration"
    brand: str = Field(default="TrendPost", min_length=1, max_length=32)
    label_ai: bool = True
    embeddings_model: str = ""
    vision_model: str = ""
    preferred_hashtags: list[str] = Field(default_factory=list)
    mode: Literal["assisted", "api"] = "assisted"

    @model_validator(mode="after")
    def check_weights(self) -> "Settings":
        if set(self.weights) != {"recency", "sources", "popularity", "niche"} or not sum(
            self.weights.values()
        ):
            raise ValueError("Provide all four weights and a positive total.")
        return self


def load() -> Settings:
    load_dotenv(".env")
    p = Path("config.yaml")
    return Settings.model_validate(
        (yaml.safe_load(p.read_text("utf8")) or {}) if p.exists() else {}
    )
