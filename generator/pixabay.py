"""Free 2D character clips from Pixabay — fetched at runtime, never bundled.

License (Pixabay Content License, checked 2026-12-21): content may be
used free, modified and adapted into new works (like our videos), with
no attribution required. But it may NOT be sold or distributed on a
standalone basis — so stock files are never committed to this repo.
Instead the generator downloads a clip at runtime with the user's own
free Pixabay API key, caches it locally (.cache/pixabay/, git-ignored),
and composites it into the video. Users can also download clips
themselves from pixabay.com and drop them in assets/local/ (also
git-ignored). Credit metadata is saved next to the output either way.
"""
from __future__ import annotations

import hashlib
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

API_URL = "https://pixabay.com/api/videos/"
CACHE_DIR = Path(".cache/pixabay")
LOCAL_DIR = Path("assets/local")
VIDEO_EXTS = {".mp4", ".mov", ".webm", ".mkv"}


class PixabayError(RuntimeError):
    pass


def local_assets(folder: str | Path = LOCAL_DIR) -> list[Path]:
    """User-downloaded character clips in assets/local/ (never committed)."""
    folder = Path(folder)
    if not folder.exists():
        return []
    return sorted(p for p in folder.iterdir()
                  if p.is_file() and p.suffix.lower() in VIDEO_EXTS)


def _cache_key(query: str) -> str:
    return hashlib.sha256(query.encode()).hexdigest()[:16]


def search_videos(api_key: str, query: str, per_page: int = 20,
                  cache_dir: Path = CACHE_DIR, opener=None) -> list[dict]:
    """Search Pixabay videos; JSON response cached 24h (API requirement)."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_file = cache_dir / f"search-{_cache_key(query)}.json"
    if cache_file.exists() and time.time() - cache_file.stat().st_mtime < 86400:
        data = json.loads(cache_file.read_text(encoding="utf-8"))
    else:
        params = urllib.parse.urlencode({
            "key": api_key, "q": query, "per_page": per_page,
            "video_type": "animation", "safesearch": "true",
        })
        req = urllib.request.Request(
            f"{API_URL}?{params}",
            headers={"User-Agent": "animated-hindi-video-generator"})
        open_fn = opener or urllib.request.urlopen
        try:
            with open_fn(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception as exc:  # network / HTTP / JSON
            raise PixabayError(f"Pixabay search failed: {exc}") from exc
        cache_file.write_text(json.dumps(data), encoding="utf-8")
    return data.get("hits", [])


def pick_video(hits: list[dict]) -> dict | None:
    """Prefer a vertical-ish animation with a medium/small file."""
    best, best_score = None, -1
    for hit in hits:
        videos = hit.get("videos", {})
        file = videos.get("medium") or videos.get("small") or videos.get("tiny")
        if not file or not file.get("url"):
            continue
        w, h = file.get("width", 0), file.get("height", 0)
        score = (h / w if w else 0) + (0.5 if hit.get("type") == "animation" else 0)
        if score > best_score:
            best, best_score = hit, score
    return best


def download_video(hit: dict, cache_dir: Path = CACHE_DIR,
                   opener=None) -> tuple[Path, dict]:
    """Download the chosen clip into the local cache (not the repo)."""
    videos = hit.get("videos", {})
    file = videos.get("medium") or videos.get("small") or videos.get("tiny")
    if not file or not file.get("url"):
        raise PixabayError("Pixabay hit has no downloadable video file")
    cache_dir.mkdir(parents=True, exist_ok=True)
    dest = cache_dir / f"pixabay-{hit.get('id', 'clip')}.mp4"
    if not dest.exists() or dest.stat().st_size == 0:
        req = urllib.request.Request(
            file["url"], headers={"User-Agent": "animated-hindi-video-generator"})
        open_fn = opener or urllib.request.urlopen
        try:
            with open_fn(req, timeout=180) as resp, open(dest, "wb") as fh:
                while chunk := resp.read(1 << 20):
                    fh.write(chunk)
        except Exception as exc:
            dest.unlink(missing_ok=True)
            raise PixabayError(f"Pixabay download failed: {exc}") from exc
    credit = {
        "source": "Pixabay",
        "id": hit.get("id"),
        "page_url": hit.get("pageURL", ""),
        "author": hit.get("user", ""),
        "tags": hit.get("tags", ""),
        "license": "Pixabay Content License — free use in new works, "
                   "no standalone redistribution",
        "cached_file": str(dest),
    }
    return dest, credit


def fetch_character(api_key: str, query: str = "2d character animation",
                    cache_dir: Path = CACHE_DIR) -> tuple[Path, dict]:
    hits = search_videos(api_key, query, cache_dir=cache_dir)
    hit = pick_video(hits)
    if hit is None:
        raise PixabayError(f"no Pixabay animation found for {query!r}")
    return download_video(hit, cache_dir=cache_dir)
