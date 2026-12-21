"""HTTP provider adapters — the user's own keys, the user's own limits.

Contracts (full detail in docs/providers.md):

Brain   POST {MASTER_CREOX_API_URL}/api/v1/chat/completions
        Authorization: Bearer <key>
        {"model": "creox", "messages": [{"role": "user", "content": "..."}]}
        -> {"reply": "..."}

Video   POST {VIDEO_API_URL}   Authorization: Bearer <key>
        {"prompt": "...", "duration_seconds": 6, "aspect_ratio": "9:16"}
        -> {"video_url": "https://..."}  or raw video bytes

Image   POST {IMAGE_API_URL}   Authorization: Bearer <key>
        {"prompt": "...", "aspect_ratio": "9:16"}
        -> {"image_url": "https://..."}  or raw image bytes

TTS     POST {TTS_API_URL}     Authorization: Bearer <key>
        {"text": "...", "voice": "default", "language": "hi-IN"}
        -> {"audio_url": "https://..."}  or raw audio bytes

Any service that speaks these shapes works. Keys come from the
environment and are never logged or written to disk.
"""
from __future__ import annotations

import json
import urllib.request
from pathlib import Path

from .config import Config


class ProviderError(RuntimeError):
    pass


def _request(url: str, key: str, payload: dict, timeout: int) -> tuple[bytes, str]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    if key:
        req.add_header("Authorization", f"Bearer {key}")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read(), resp.headers.get_content_type()
    except Exception as exc:  # network, HTTP, timeout — surface plainly
        raise ProviderError(f"POST {url} failed: {exc}") from exc


def _download(url: str, timeout: int) -> bytes:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return resp.read()
    except Exception as exc:
        raise ProviderError(f"download {url} failed: {exc}") from exc


def _media_bytes(body: bytes, ctype: str, url_field: str, timeout: int) -> bytes:
    if ctype == "application/json":
        try:
            data = json.loads(body)
        except json.JSONDecodeError as exc:
            raise ProviderError(f"provider returned invalid JSON: {exc}") from exc
        url = data.get(url_field) or data.get("url")
        if not url:
            raise ProviderError(
                f"provider JSON has no '{url_field}': {str(data)[:200]}")
        return _download(url, timeout)
    return body


def brain_script(cfg: Config, topic: str, field: str) -> list[dict]:
    """Ask the brain API for an 8-beat script as JSON."""
    prompt = (
        f"Write a 45-60 second Hindi (Roman/Hinglish) animated short video "
        f"script on topic '{topic}' in field '{field}'. Reply with ONLY a "
        f"JSON list of 8 objects, each with keys overlay (2-4 words), "
        f"narration (1-2 sentences), scene (one word). Beat order: hook, "
        f"problem, point, point, point, example, lesson, follow call. "
        f"No markdown, no extra text."
    )
    body, _ = _request(
        f"{cfg.brain_url}/api/v1/chat/completions", cfg.brain_key,
        {"model": cfg.brain_model,
         "messages": [{"role": "user", "content": prompt}]},
        cfg.timeout)
    try:
        reply = json.loads(body)["reply"]
        start, end = reply.index("["), reply.rindex("]") + 1
        beats = json.loads(reply[start:end])
    except (KeyError, ValueError, json.JSONDecodeError) as exc:
        raise ProviderError(f"brain reply was not usable JSON: {exc}") from exc
    if not isinstance(beats, list) or len(beats) < 4:
        raise ProviderError("brain returned too few beats")
    out = []
    for b in beats[:10]:
        out.append({
            "overlay": str(b.get("overlay", ""))[:40],
            "narration": str(b.get("narration", "")),
            "scene": str(b.get("scene", "scene")),
        })
    return out


def video_clip(cfg: Config, prompt: str, seconds: float, dest: Path) -> Path:
    body, ctype = _request(
        cfg.video_url, cfg.video_key,
        {"prompt": prompt, "duration_seconds": seconds,
         "aspect_ratio": "9:16"}, cfg.timeout)
    dest.write_bytes(_media_bytes(body, ctype, "video_url", cfg.timeout))
    return dest


def image_scene(cfg: Config, prompt: str, dest: Path) -> Path:
    body, ctype = _request(
        cfg.image_url, cfg.image_key,
        {"prompt": prompt, "aspect_ratio": "9:16"}, cfg.timeout)
    dest.write_bytes(_media_bytes(body, ctype, "image_url", cfg.timeout))
    return dest


def tts_audio(cfg: Config, text: str, dest: Path) -> Path:
    body, ctype = _request(
        cfg.tts_url, cfg.tts_key,
        {"text": text, "voice": cfg.tts_voice, "language": "hi-IN"},
        cfg.timeout)
    dest.write_bytes(_media_bytes(body, ctype, "audio_url", cfg.timeout))
    return dest
