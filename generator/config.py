"""Configuration from environment variables and an optional .env file.

Keys are read from the environment only and are never written to disk,
logged, or committed. Copy .env.example to .env and fill in your own keys.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def load_dotenv(path: str | Path = ".env") -> None:
    """Load KEY=VALUE lines from .env into os.environ (existing wins)."""
    p = Path(path)
    if not p.exists():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip().strip("'\"")
        if key and key not in os.environ:
            os.environ[key] = value


@dataclass
class Config:
    # Script brain (Master CreoX API or any compatible chat endpoint)
    brain_url: str = ""          # e.g. https://master-creox-api.onrender.com
    brain_key: str = ""
    brain_model: str = "creox"
    # Generic HTTP providers (see docs/providers.md for the contracts)
    image_url: str = ""
    image_key: str = ""
    video_url: str = ""
    video_key: str = ""
    tts_url: str = ""
    tts_key: str = ""
    tts_voice: str = "default"
    # Pixabay free 2D character clips (runtime fetch, never bundled)
    pixabay_key: str = ""
    character_query: str = "2d character animation"
    timeout: int = 180

    @classmethod
    def from_env(cls, dotenv: str | Path = ".env") -> "Config":
        load_dotenv(dotenv)
        e = os.environ.get
        return cls(
            brain_url=e("MASTER_CREOX_API_URL", "").rstrip("/"),
            brain_key=e("MASTER_CREOX_API_KEY", ""),
            brain_model=e("MASTER_CREOX_API_MODEL", "creox"),
            image_url=e("IMAGE_API_URL", "").rstrip("/"),
            image_key=e("IMAGE_API_KEY", ""),
            video_url=e("VIDEO_API_URL", "").rstrip("/"),
            video_key=e("VIDEO_API_KEY", ""),
            tts_url=e("TTS_API_URL", "").rstrip("/"),
            tts_key=e("TTS_API_KEY", ""),
            tts_voice=e("TTS_API_VOICE", "default"),
            pixabay_key=e("PIXABAY_API_KEY", ""),
            character_query=e("CHARACTER_QUERY", "2d character animation"),
            timeout=int(e("GENERATOR_TIMEOUT", "180")),
        )

    @property
    def has_brain(self) -> bool:
        return bool(self.brain_url and self.brain_key)

    @property
    def has_video(self) -> bool:
        return bool(self.video_url)

    @property
    def has_image(self) -> bool:
        return bool(self.image_url)

    @property
    def has_pixabay(self) -> bool:
        return bool(self.pixabay_key)

    @property
    def has_tts(self) -> bool:
        return bool(self.tts_url)

    def summary(self) -> dict:
        """Which providers are configured (never the key values)."""
        return {
            "brain": self.has_brain,
            "video": self.has_video,
            "image": self.has_image,
            "tts": self.has_tts,
            "pixabay": self.has_pixabay,
        }
