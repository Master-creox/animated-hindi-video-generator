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

Named   pollinations (free, no key) / huggingface (HF_TOKEN) images;
        agnes (free-trial key) / fal / replicate moving clips.
        Setup + cost truth: docs/provider-setup.md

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


# ------------------------------------------------- named AI providers
# FB-style quality routes (setup + cost truth: docs/provider-setup.md):
#   pollinations  free, NO key (1 image/45s per IP, small logo, ~768px)
#   huggingface   your HF token (no free inference credit since late
#                 2026 — buy credits or PRO; FLUX schnell is cheapest)
#   agnes         your free Agnes key, agnes-video-2.5-flash moving
#                 clips at $0 trial price (limited-time promotion)
#   fal/replicate your key, paid per second of video
import time
import urllib.error
import urllib.parse

_IMAGE_MAGIC = (b"\xff\xd8\xff", b"\x89PNG", b"RIFF", b"GIF8")


def _check_image(data: bytes, who: str) -> bytes:
    if len(data) < 2000 or not data.startswith(_IMAGE_MAGIC):
        raise ProviderError(
            f"{who} did not return an image ({len(data)} bytes): "
            f"{data[:160]!r}")
    return data


def _get(url: str, key: str, timeout: int) -> tuple[bytes, str, dict]:
    req = urllib.request.Request(url, method="GET")
    req.add_header("User-Agent", "animated-hindi-video-generator/1.0")
    if key:
        req.add_header("Authorization", f"Bearer {key}")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return (resp.read(), resp.headers.get_content_type(),
                    dict(resp.headers))
    except urllib.error.HTTPError as exc:
        body = exc.read()[:300]
        raise ProviderError(
            f"GET {url.split('?')[0]} -> HTTP {exc.code}: {body!r} "
            f"(Retry-After: {exc.headers.get('Retry-After')})") from exc
    except Exception as exc:
        raise ProviderError(f"GET {url.split('?')[0]} failed: {exc}") from exc


def pollinations_image(cfg: Config, prompt: str, dest: Path,
                       seed: int | None = None) -> Path:
    """Free Pollinations scene image. No key = classic API (Sana model,
    1 image per 45s per IP, small logo, scaled into a 768x768 area —
    we ask 576x1024 and upscale in assembly). With POLLINATIONS_API_KEY
    the keyed gen.pollinations.ai route is used (no logo/limit, model
    from POLLINATIONS_MODEL). On the free 402 limit we wait out the
    Retry-After once (max ~70s) and retry, so a full 8-beat video
    still completes, just slowly."""
    seed = cfg.seed if seed is None else seed
    q = urllib.parse.quote(prompt[:1500])
    if cfg.pollinations_key:
        url = (f"https://gen.pollinations.ai/image/{q}"
               f"?width=720&height=1280&seed={seed}&safe=true")
        if cfg.pollinations_model:
            url += f"&model={urllib.parse.quote(cfg.pollinations_model)}"
        body, _, _ = _get(url, cfg.pollinations_key, cfg.timeout)
    else:
        url = (f"https://image.pollinations.ai/prompt/{q}"
               f"?width=576&height=1024&seed={seed}&safe=true")
        try:
            body, _, _ = _get(url, "", cfg.timeout)
        except ProviderError as exc:
            if not any(c in str(exc) for c in ("402", "429", "503")):
                raise
            wait = 50
            for token in str(exc).replace(")", " ").split():
                if token.isdigit():
                    wait = min(70, int(token) + 3)
            time.sleep(wait)          # free slot: 1 image / 45s per IP
            body, _, _ = _get(url, "", cfg.timeout)
    dest.write_bytes(_check_image(body, "pollinations"))
    return dest


def huggingface_image(cfg: Config, prompt: str, dest: Path,
                      seed: int | None = None) -> Path:
    """Scene image via Hugging Face Inference Providers (your HF_TOKEN).
    Default model FLUX.1-schnell (cheapest, Apache-2.0). NOTE: free HF
    accounts have had no included inference credit since late 2026 —
    calls 402 until you buy credits or go PRO (docs/provider-setup.md)."""
    if not cfg.hf_token:
        raise ProviderError("HF_TOKEN not set (see docs/provider-setup.md)")
    seed = cfg.seed if seed is None else seed
    url = (f"https://router.huggingface.co/hf-inference/models/"
           f"{cfg.hf_model}")
    body, ctype = _request(
        url, cfg.hf_token,
        {"inputs": prompt,
         "parameters": {"width": 720, "height": 1280, "seed": seed}},
        cfg.timeout)
    if ctype == "application/json":
        raise ProviderError(f"huggingface error: {body[:240]!r}")
    dest.write_bytes(_check_image(body, "huggingface"))
    return dest


def ai_image(cfg: Config, provider: str, prompt: str, dest: Path,
             seed: int | None = None) -> Path:
    """Dispatch to the chosen image adapter."""
    if provider == "pollinations":
        return pollinations_image(cfg, prompt, dest, seed)
    if provider == "huggingface":
        return huggingface_image(cfg, prompt, dest, seed)
    if provider == "generic":
        return image_scene(cfg, prompt, dest)
    raise ProviderError(f"unknown image provider: {provider}")


def agnes_video(cfg: Config, prompt: str, seconds: float,
                dest: Path) -> Path:
    """Moving clip via Agnes AI (your free AGNES_API_KEY).

    agnes-video-2.5-flash: 4-12s clips, 720P only, $0 Angel User
    trial price at time of writing (limited-time promotion; list
    $0.025/s). Async job: POST /v1/videos, then poll the retrieval
    endpoint until status=completed, download the top-level url.
    Known upstream quirk: 9:16 output can come back rotated — the
    pipeline normalizes every provider clip to 1080x1920."""
    if not cfg.agnes_key:
        raise ProviderError("AGNES_API_KEY not set "
                            "(see docs/provider-setup.md)")
    base = "https://apihub.agnes-ai.com"
    body, _ = _request(
        f"{base}/v1/videos", cfg.agnes_key,
        {"model": cfg.agnes_model, "prompt": prompt[:2000],
         "seconds": str(max(4, min(12, round(seconds)))),
         "mode": "text", "size": "720P", "aspect_ratio": "9:16",
         "seed": cfg.seed, "n": 1},
        cfg.timeout)
    try:
        data = json.loads(body)
    except json.JSONDecodeError as exc:
        raise ProviderError(f"agnes reply not JSON: {body[:200]!r}") from exc
    video_id = data.get("video_id") or data.get("id")
    if not video_id:
        raise ProviderError(f"agnes reply has no video_id: {str(data)[:200]}")
    deadline = time.time() + max(cfg.timeout, 600)
    poll = (f"{base}/agnesapi?video_id={urllib.parse.quote(str(video_id))}"
            f"&model_name={urllib.parse.quote(cfg.agnes_model)}")
    while time.time() < deadline:
        body, _, _ = _get(poll, cfg.agnes_key, 60)
        data = json.loads(body)
        status = str(data.get("status", "")).lower()
        if status == "completed" and data.get("url"):
            dest.write_bytes(_download(data["url"], cfg.timeout))
            return dest
        if status in ("failed", "error", "cancelled"):
            raise ProviderError(f"agnes job {status}: {str(data)[:200]}")
        time.sleep(5)
    raise ProviderError("agnes job timed out waiting for completion")


def fal_video(cfg: Config, prompt: str, seconds: float,
              dest: Path) -> Path:
    """Moving clip via fal.ai queue API (your FAL_KEY, paid per second;
    model from FAL_VIDEO_MODEL). Submit -> poll status -> fetch result."""
    if not cfg.fal_key:
        raise ProviderError("FAL_KEY not set (see docs/provider-setup.md)")
    url = f"https://queue.fal.run/{cfg.fal_model}"
    data = json.dumps({"prompt": prompt[:2000],
                       "aspect_ratio": "9:16",
                       "duration": str(max(4, min(12, round(seconds))))}
                      ).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("Authorization", f"Key {cfg.fal_key}")
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            job = json.loads(resp.read())
    except Exception as exc:
        raise ProviderError(f"fal submit failed: {exc}") from exc
    status_url, result_url = job.get("status_url"), job.get("response_url")
    if not status_url or not result_url:
        raise ProviderError(f"fal reply missing urls: {str(job)[:200]}")
    deadline = time.time() + max(cfg.timeout, 600)
    while time.time() < deadline:
        req = urllib.request.Request(status_url, method="GET")
        req.add_header("Authorization", f"Key {cfg.fal_key}")
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                state = json.loads(resp.read()).get("status", "")
        except Exception as exc:
            raise ProviderError(f"fal status failed: {exc}") from exc
        if state == "COMPLETED":
            req = urllib.request.Request(result_url, method="GET")
            req.add_header("Authorization", f"Key {cfg.fal_key}")
            with urllib.request.urlopen(req, timeout=60) as resp:
                result = json.loads(resp.read())
            video = (result.get("video") or {}).get("url") \
                or result.get("video_url") or result.get("url")
            if not video:
                raise ProviderError(
                    f"fal result has no video url: {str(result)[:200]}")
            dest.write_bytes(_download(video, cfg.timeout))
            return dest
        if state in ("FAILED", "ERROR"):
            raise ProviderError(f"fal job {state}")
        time.sleep(5)
    raise ProviderError("fal job timed out waiting for completion")


def replicate_video(cfg: Config, prompt: str, seconds: float,
                    dest: Path) -> Path:
    """Moving clip via Replicate (your REPLICATE_API_TOKEN, paid;
    model from REPLICATE_VIDEO_MODEL, owner/name)."""
    if not cfg.replicate_token:
        raise ProviderError("REPLICATE_API_TOKEN not set "
                            "(see docs/provider-setup.md)")
    url = (f"https://api.replicate.com/v1/models/"
           f"{cfg.replicate_model}/predictions")
    body, _ = _request(
        url, cfg.replicate_token,
        {"input": {"prompt": prompt[:2000], "aspect_ratio": "9:16",
                   "duration": max(4, min(12, round(seconds)))}},
        cfg.timeout)
    data = json.loads(body)
    deadline = time.time() + max(cfg.timeout, 600)
    while True:
        status = str(data.get("status", "")).lower()
        if status == "succeeded":
            out = data.get("output")
            video = out[0] if isinstance(out, list) and out else out
            if not video:
                raise ProviderError("replicate output empty")
            dest.write_bytes(_download(str(video), cfg.timeout))
            return dest
        if status in ("failed", "canceled"):
            raise ProviderError(f"replicate job {status}: "
                                f"{str(data.get('error'))[:200]}")
        get_url = (data.get("urls") or {}).get("get")
        if not get_url or time.time() > deadline:
            raise ProviderError("replicate job timed out")
        time.sleep(5)
        body, _, _ = _get(get_url, cfg.replicate_token, 60)
        data = json.loads(body)


def ai_video(cfg: Config, provider: str, prompt: str, seconds: float,
             dest: Path) -> Path:
    """Dispatch to the chosen video adapter."""
    if provider == "agnes":
        return agnes_video(cfg, prompt, seconds, dest)
    if provider == "fal":
        return fal_video(cfg, prompt, seconds, dest)
    if provider == "replicate":
        return replicate_video(cfg, prompt, seconds, dest)
    if provider == "generic":
        return video_clip(cfg, prompt, seconds, dest)
    raise ProviderError(f"unknown video provider: {provider}")
