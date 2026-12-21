"""End-to-end pipeline: script -> scenes -> voice -> assemble -> text pack.

Provider mode uses the user's own API keys (their limits). Demo mode
needs no keys at all: template script, locally rendered animated scenes
(every beat moving), and a generated music bed instead of voiceover.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from . import providers, scenes, templates
from .config import Config

HOST_PROMPT = (
    "Flat 2D cartoon animation, vertical 9:16, young college student host "
    "in a plain black coat with gold trim, glasses, clean-shaven, "
    "consistent character in every scene. Scene: "
)


def _run(cmd: list[str]) -> None:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"{cmd[0]} failed: {proc.stderr[-600:]}")


def _music_bed(seconds: float, dest: Path) -> Path:
    """Gentle generated pad (demo mode, when no TTS key is configured)."""
    expr = ("0.10*sin(2*PI*220*t)+0.08*sin(2*PI*330*t)"
            "+0.06*sin(2*PI*440*t)*(0.6+0.4*sin(2*PI*0.25*t))")
    _run(["ffmpeg", "-y", "-f", "lavfi",
          "-i", f"aevalsrc={expr}:d={seconds}:s=44100",
          "-c:a", "aac", str(dest)])
    return dest


def _concat_with_audio(clips: list[Path], audio: Path, dest: Path,
                       work: Path) -> Path:
    listing = work / "concat.txt"
    listing.write_text("".join(f"file '{c.resolve()}'\n" for c in clips),
                       encoding="utf-8")
    _run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(listing),
          "-i", str(audio),
          "-vf", "scale=1080:1920:flags=lanczos,"
                 "scale=in_range=pc:out_range=tv,format=yuv420p",
          "-r", "30", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
          "-c:a", "aac", "-shortest", "-movflags", "+faststart", str(dest)])
    return dest


def _image_to_clip(image: Path, seconds: float, dest: Path) -> Path:
    frames = int(seconds * 30)
    _run(["ffmpeg", "-y", "-loop", "1", "-i", str(image),
          "-vf", (f"scale=1080:1920:force_original_aspect_ratio=increase,"
                  f"crop=1080:1920,zoompan=z='min(zoom+0.0012,1.18)'"
                  f":d={frames}:s=720x1280:fps=30"),
          "-t", str(seconds), "-an", "-c:v", "libx264",
          "-pix_fmt", "yuv420p", str(dest)])
    return dest


def generate(topic: str, field: str = "general", mode: str = "moving",
             out_dir: str | Path = "outputs/video", demo: bool = False,
             beat_seconds: float = 5.0, cfg: Config | None = None,
             log=print) -> dict:
    cfg = cfg or Config.from_env()
    out = Path(out_dir)
    work = out / "work"
    work.mkdir(parents=True, exist_ok=True)
    providers_used = cfg.summary()
    if demo:
        providers_used = {k: False for k in providers_used}

    # 1) Script ------------------------------------------------------------
    script_source = "template (offline demo)"
    beats = None
    if not demo and cfg.has_brain:
        try:
            beats = providers.brain_script(cfg, topic, field)
            script_source = "Master CreoX API brain"
        except providers.ProviderError as exc:
            log(f"brain failed, using template script: {exc}")
    if beats is None:
        beats = templates.make_beats(topic, field)
    log(f"script: {len(beats)} beats from {script_source}")

    # 2) Scenes (every beat moving) ---------------------------------------
    clips: list[Path] = []
    for i, beat in enumerate(beats):
        dest = work / f"beat_{i:02d}.mp4"
        prompt = HOST_PROMPT + f"{beat['overlay']}. {beat['narration']}"
        done = False
        if not demo and mode == "moving" and cfg.has_video:
            try:
                providers.video_clip(cfg, prompt, beat_seconds, dest)
                done = True
                log(f"beat {i}: video provider clip")
            except providers.ProviderError as exc:
                log(f"beat {i}: video provider failed ({exc}); local scene")
        if not done and not demo and cfg.has_image:
            try:
                img = work / f"beat_{i:02d}.jpg"
                providers.image_scene(cfg, prompt, img)
                _image_to_clip(img, beat_seconds, dest)
                done = True
                log(f"beat {i}: image provider + zoom")
            except (providers.ProviderError, RuntimeError) as exc:
                log(f"beat {i}: image provider failed ({exc}); local scene")
        if not done:
            scenes.render_beat_clip(beat, topic, i, len(beats),
                                    beat_seconds, dest)
            log(f"beat {i}: local animated scene")
        clips.append(dest)

    # 3) Voice / audio ------------------------------------------------------
    total_seconds = beat_seconds * len(beats)
    audio = work / "audio.m4a"
    voice_source = "generated music bed (demo, no voiceover)"
    if not demo and cfg.has_tts:
        try:
            parts = []
            for i, beat in enumerate(beats):
                part = work / f"voice_{i:02d}.mp3"
                providers.tts_audio(cfg, beat["narration"], part)
                parts.append(part)
            listing = work / "voice_concat.txt"
            listing.write_text(
                "".join(f"file '{p.resolve()}'\n" for p in parts),
                encoding="utf-8")
            _run(["ffmpeg", "-y", "-f", "concat", "-safe", "0",
                  "-i", str(listing), "-c:a", "aac", str(audio)])
            voice_source = "TTS provider (user key)"
        except (providers.ProviderError, RuntimeError) as exc:
            log(f"TTS failed ({exc}); music bed instead")
            _music_bed(total_seconds, audio)
    else:
        _music_bed(total_seconds, audio)
    log(f"audio: {voice_source}")

    # 4) Assemble + text pack ----------------------------------------------
    video = _concat_with_audio(clips, audio, out / "video.mp4", work)
    caption, pin = templates.caption_and_pin(topic, field, beats)
    poster = scenes.make_poster(topic, beats[0], out / "poster.jpg")
    (out / "caption.txt").write_text(caption + "\n", encoding="utf-8")
    (out / "pin.txt").write_text(pin + "\n", encoding="utf-8")
    (out / "script.md").write_text(
        f"# {topic}\n\nField: {field} | Script: {script_source} | "
        f"Voice: {voice_source}\n\n" + "\n".join(
            f"{i + 1}. **{b['overlay']}** — {b['narration']}"
            for i, b in enumerate(beats)) + "\n", encoding="utf-8")
    meta = {
        "topic": topic, "field": field, "mode": mode,
        "demo": bool(demo or not any(providers_used.values())),
        "script_source": script_source, "voice_source": voice_source,
        "providers_configured": providers_used,
        "beats": len(beats), "beat_seconds": beat_seconds,
        "video": str(video), "poster": str(poster),
        "caption": caption, "pin": pin,
    }
    (out / "result.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"done: {video}")
    return meta
