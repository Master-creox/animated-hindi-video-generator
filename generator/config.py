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
    # Named AI providers (docs/provider-setup.md). Empty provider =
    # auto: use whichever key below is configured, else offline demo.
    image_provider: str = ""     # pollinations | huggingface | generic
    video_provider: str = ""     # agnes | fal | replicate | generic
    pollinations_key: str = ""   # optional; classic API needs no key
    pollinations_model: str = ""  # keyed tier model, e.g. flux
    hf_token: str = ""
    hf_model: str = "black-forest-labs/FLUX.1-schnell"
    agnes_key: str = ""
    agnes_model: str = "agnes-video-2.5-flash"
    fal_key: str = ""
    fal_model: str = "fal-ai/minimax/hailuo-02/standard/text-to-video"
    replicate_token: str = ""
    replicate_model: str = "minimax/video-01"
    seed: int = 42               # same seed = same character look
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
            image_provider=e("IMAGE_PROVIDER", "").strip().lower(),
            video_provider=e("VIDEO_PROVIDER", "").strip().lower(),
            pollinations_key=e("POLLINATIONS_API_KEY", ""),
            pollinations_model=e("POLLINATIONS_MODEL", ""),
            hf_token=e("HF_TOKEN", "") or e("HUGGINGFACE_TOKEN", ""),
            hf_model=e("HF_IMAGE_MODEL",
                       "black-forest-labs/FLUX.1-schnell"),
            agnes_key=e("AGNES_API_KEY", ""),
            agnes_model=e("AGNES_VIDEO_MODEL", "agnes-video-2.5-flash"),
            fal_key=e("FAL_KEY", "") or e("FAL_API_KEY", ""),
            fal_model=e("FAL_VIDEO_MODEL",
                        "fal-ai/minimax/hailuo-02/standard/text-to-video"),
            replicate_token=e("REPLICATE_API_TOKEN", ""),
            replicate_model=e("REPLICATE_VIDEO_MODEL", "minimax/video-01"),
            seed=int(e("GENERATOR_SEED", "42")),
            timeout=int(e("GENERATOR_TIMEOUT", "180")),
        )

    @property
    def has_brain(self) -> bool:
        return bool(self.brain_url and self.brain_key)

    @property
    def has_video(self) -> bool:
        return bool(self.video_url or self.agnes_key or self.fal_key
                    or self.replicate_token)

    @property
    def has_image(self) -> bool:
        # Pollinations classic needs no key, but only runs when the
        # user explicitly picks it (--ai-images pollinations or
        # IMAGE_PROVIDER=pollinations): it is slow (1 image / 45s).
        return bool(self.image_url or self.hf_token
                    or self.image_provider == "pollinations")

    def resolved_video_provider(self, choice: str = "auto") -> str:
        """Which video adapter to use ('' = none configured)."""
        pick = (choice or "auto").lower()
        if pick == "auto":
            pick = self.video_provider or "auto"
        if pick != "auto":
            return "" if pick == "none" else pick
        if self.agnes_key:
            return "agnes"
        if self.fal_key:
            return "fal"
        if self.replicate_token:
            return "replicate"
        if self.video_url:
            return "generic"
        return ""

    def resolved_image_provider(self, choice: str = "auto") -> str:
        """Which image adapter to use ('' = none configured)."""
        pick = (choice or "auto").lower()
        if pick == "auto":
            pick = self.image_provider or "auto"
        if pick != "auto":
            return "" if pick == "none" else pick
        if self.hf_token:
            return "huggingface"
        if self.image_url:
            return "generic"
        return ""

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
            "agnes_video": bool(self.agnes_key),
            "fal_video": bool(self.fal_key),
            "replicate_video": bool(self.replicate_token),
            "huggingface_image": bool(self.hf_token),
            "pollinations_image": self.image_provider == "pollinations",
        }
