"""End-to-end pipeline: script -> scenes -> voice -> assemble -> text pack.

Provider mode uses the user's own API keys (their limits). Demo mode
needs no keys at all: template script, locally rendered animated scenes
(every beat moving), and a generated music bed instead of voiceover.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from . import pixabay, providers, scenes, templates, voices
from .config import Config

def _cast_prompt(cast: str) -> str:
    """Provider-mode character prompt for the selected cast."""
    who = scenes.CASTS.get(cast, scenes.CASTS["fb-host1"])["prompt"]
    return ("Flat 2D cartoon animation, vertical 9:16, " + who +
            ", consistent character in every scene. Scene: ")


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


def mouth_levels_for_audio(audio: Path, seconds: float,
                           fps: int = scenes.FPS) -> list[float]:
    """Per-frame mouth openness 0..1 from a voice track's amplitude.

    Decodes the audio to raw PCM with ffmpeg, takes RMS loudness per
    frame, normalizes against the track's loud parts and gates
    silence, so the character's mouth opens when the voice speaks
    and closes in pauses. Returns [] if the audio cannot be read.
    """
    import array
    import math
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(audio),
         "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
        capture_output=True)
    if proc.returncode != 0 or not proc.stdout:
        return []
    samples = array.array("h")
    samples.frombytes(proc.stdout[:len(proc.stdout) // 2 * 2])
    per_frame = max(1, 16000 // fps)
    rms = []
    for start in range(0, len(samples), per_frame):
        chunk = samples[start:start + per_frame]
        if not chunk:
            break
        rms.append(math.sqrt(sum(v * v for v in chunk) / len(chunk)))
    if not rms:
        return []
    loud = sorted(rms)[int(len(rms) * 0.9)] or max(rms) or 1.0
    levels, prev = [], 0.0
    for value in rms:
        level = min(1.0, value / loud * 1.15)
        if level < 0.08:                    # silence gate: mouth shut
            level = 0.0
        prev = max(level, prev * 0.55)      # smooth the closing
        if level == 0.0 and prev < 0.12:    # then shut fully
            prev = 0.0
        levels.append(round(prev, 3))
    frames = max(1, int(seconds * fps))
    if len(levels) < frames:                # pad the padded tail shut
        levels += [0.0] * (frames - len(levels))
    return levels[:frames]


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


def _composite_character(scene_clip: Path, character: Path, seconds: float,
                         start: float, dest: Path) -> Path:
    """Overlay a character clip into the scene's framed panel."""
    x0, y0, x1, y1 = scenes.PANEL
    pw, ph = x1 - x0, y1 - y0
    _run(["ffmpeg", "-y", "-i", str(scene_clip),
          "-stream_loop", "-1", "-ss", str(start), "-i", str(character),
          "-filter_complex",
          f"[1:v]scale={pw}:{ph}:force_original_aspect_ratio=increase,"
          f"crop={pw}:{ph},fps=30,trim=duration={seconds},"
          f"setpts=PTS-STARTPTS[char];[0:v][char]overlay={x0}:{y0}",
          "-t", str(seconds), "-an", "-c:v", "libx264",
          "-pix_fmt", "yuv420p", "-preset", "veryfast", "-crf", "20",
          str(dest)])
    return dest


def generate(topic: str, field: str = "general", mode: str = "moving",
             out_dir: str | Path = "outputs/video", demo: bool = False,
             beat_seconds: float = 5.0, cfg: Config | None = None,
             character: str = "auto", roleplay: bool = False,
             script_file: str | None = None, voice: str = "auto",
             cast: str = "fb-host1",
             log=print) -> dict:
    cfg = cfg or Config.from_env()
    cast = cast if cast in scenes.CASTS else "fb-host1"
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
    if script_file:
        beats = voices.parse_script(
            Path(script_file).read_text(encoding="utf-8"))
        script_source = f"dialogue script {script_file}"
    elif roleplay:
        beats = templates.roleplay_beats(topic)
        script_source = "roleplay template (host/guest/villain)"
    elif beats is None:
        beats = templates.make_beats(topic, field)
    log(f"script: {len(beats)} beats from {script_source}")

    # 1a) Free per-character voices (roleplay) ---------------------------
    durations = [beat_seconds] * len(beats)
    voice_parts: list[Path] = []
    voice_source = None
    want_voice = voice != "none" and (roleplay or script_file
                                      or voice in ("edge", "piper"))
    if want_voice:
        try:
            engines = set()
            for i, beat in enumerate(beats):
                part = work / f"voice_{i:02d}.mp3"
                engines.add(voices.synth(
                    beat["narration"], beat.get("speaker", "host"),
                    part, engine=voice))
                voice_parts.append(part)
                probe = subprocess.run(
                    ["ffprobe", "-v", "error", "-show_entries",
                     "format=duration", "-of", "csv=p=0", str(part)],
                    capture_output=True, text=True)
                aud = float(probe.stdout.strip() or beat_seconds)
                durations[i] = max(3.2, aud + 0.55)
            voice_source = " + ".join(sorted(engines)) + " (per-character)"
            log(f"voices: {voice_source}")
        except voices.VoiceError as exc:
            log(f"free voices unavailable ({exc}); fallback audio")
            voice_parts = []
            durations = [beat_seconds] * len(beats)

    # 1b) Character clip source (Pixabay runtime fetch / local / drawn) --
    character_clips: list[Path] = []
    character_credit = None
    character_source = f"built-in cast {cast} ({scenes.CASTS[cast]['label']})"
    if character in ("auto", "local"):
        character_clips = pixabay.local_assets()
        if character_clips:
            character_source = f"local assets ({len(character_clips)} clips)"
    if not character_clips and character in ("auto", "pixabay") \
            and not demo and cfg.has_pixabay:
        try:
            clip, character_credit = pixabay.fetch_character(
                cfg.pixabay_key, cfg.character_query)
            character_clips = [clip]
            character_source = "Pixabay (runtime fetch, user key)"
        except pixabay.PixabayError as exc:
            log(f"pixabay failed ({exc}); built-in cast {cast}")
    log(f"cast: {cast} | character clips: {character_source}")

    # 1c) TTS provider voice before scenes (mouth sync needs the audio)
    tts_parts: list[Path] = []
    if not voice_parts and not demo and cfg.has_tts:
        try:
            for i, beat in enumerate(beats):
                part = work / f"voice_{i:02d}.mp3"
                providers.tts_audio(cfg, beat["narration"], part)
                tts_parts.append(part)
            voice_source = "TTS provider (user key)"
        except (providers.ProviderError, RuntimeError) as exc:
            log(f"TTS failed ({exc}); music bed instead")
            tts_parts = []

    # Mouth openness per beat from the voice amplitude (demo: rhythm)
    mouth_levels = []
    for i in range(len(beats)):
        src = (voice_parts or tts_parts)
        levels = (mouth_levels_for_audio(src[i], durations[i])
                  if i < len(src) else [])
        mouth_levels.append(levels or None)
    if any(mouth_levels):
        log("mouth: synced to voice amplitude")

    # 2) Scenes (every beat moving) ---------------------------------------
    clips: list[Path] = []
    for i, beat in enumerate(beats):
        dest = work / f"beat_{i:02d}.mp4"
        prompt = _cast_prompt(scenes.resolve_cast(beat, cast)) + \
            f"{beat['overlay']}. {beat['narration']}"
        done = False
        if not demo and mode == "moving" and cfg.has_video:
            try:
                providers.video_clip(cfg, prompt, durations[i], dest)
                done = True
                log(f"beat {i}: video provider clip")
            except providers.ProviderError as exc:
                log(f"beat {i}: video provider failed ({exc}); local scene")
        if not done and not demo and cfg.has_image:
            try:
                img = work / f"beat_{i:02d}.jpg"
                providers.image_scene(cfg, prompt, img)
                _image_to_clip(img, durations[i], dest)
                done = True
                log(f"beat {i}: image provider + zoom")
            except (providers.ProviderError, RuntimeError) as exc:
                log(f"beat {i}: image provider failed ({exc}); local scene")
        if not done:
            if character_clips:
                raw = work / f"beat_{i:02d}_scene.mp4"
                scenes.render_beat_clip(beat, topic, i, len(beats),
                                        durations[i], raw,
                                        character_panel=True, cast=cast,
                                        mouth_levels=mouth_levels[i])
                _composite_character(
                    raw, character_clips[i % len(character_clips)],
                    durations[i], start=sum(durations[:i]), dest=dest)
                log(f"beat {i}: scene + character clip panel")
            else:
                scenes.render_beat_clip(beat, topic, i, len(beats),
                                        durations[i], dest, cast=cast,
                                        mouth_levels=mouth_levels[i])
                log(f"beat {i}: local animated scene")
        clips.append(dest)

    # 3) Voice / audio ------------------------------------------------------
    total_seconds = sum(durations)
    audio = work / "audio.m4a"
    if voice_parts:
        padded = []
        for i, part in enumerate(voice_parts):
            pad = work / f"voice_pad_{i:02d}.m4a"
            _run(["ffmpeg", "-y", "-i", str(part), "-af",
                  f"apad,atrim=0:{durations[i]}", "-c:a", "aac", str(pad)])
            padded.append(pad)
        listing = work / "voice_concat.txt"
        listing.write_text("".join(f"file '{q.resolve()}'\n" for q in padded),
                           encoding="utf-8")
        _run(["ffmpeg", "-y", "-f", "concat", "-safe", "0",
              "-i", str(listing), "-c:a", "aac", str(audio)])
    elif tts_parts:
        listing = work / "voice_concat.txt"
        listing.write_text(
            "".join(f"file '{q.resolve()}'\n" for q in tts_parts),
            encoding="utf-8")
        _run(["ffmpeg", "-y", "-f", "concat", "-safe", "0",
              "-i", str(listing), "-c:a", "aac", str(audio)])
    elif not voice_parts:
        voice_source = "generated music bed (demo, no voiceover)"
        _music_bed(total_seconds, audio)
    log(f"audio: {voice_source}")

    # 4) Assemble + text pack ----------------------------------------------
    video = _concat_with_audio(clips, audio, out / "video.mp4", work)
    caption, pin = templates.caption_and_pin(topic, field, beats)
    poster = scenes.make_poster(topic, beats[0], out / "poster.jpg",
                                cast=cast)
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
        "cast": cast,
        "character_source": character_source,
        "character_credit": character_credit,
        "beats": len(beats), "beat_seconds": beat_seconds,
        "video": str(video), "poster": str(poster),
        "caption": caption, "pin": pin,
    }
    (out / "result.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"done: {video}")
    return meta
