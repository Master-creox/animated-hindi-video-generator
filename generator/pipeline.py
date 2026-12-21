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

# Character prompt lock — copied word for word into every AI image /
# clip prompt (character-sheet rule: consistency comes from repeating
# the exact description, never a photo reference).
CHARACTER_LOCK = {
    "host1": "A young Indian college-student man, clean-shaven, short "
             "black hair, black-rimmed glasses, plain BLACK coat "
             "(coat is black, only thin gold piping on edges) over "
             "a dark t-shirt. Friendly, serious "
             "expression.",
    "host2": "A young Indian college-student man, clean-shaven, curly "
             "black hair, no glasses, teal hoodie with neon green "
             "accents. Friendly, serious expression.",
    "guest": "A young Indian woman, long dark hair, magenta kurta "
             "with teal dupatta, gold earrings, small bindi. Warm, "
             "expressive face.",
    "villain": "A shadowy scam-caller villain in a dark purple hood, "
               "face half in shadow, red accents, sly smirk.",
}
CHARACTER_LOCK["fb-host1"] = CHARACTER_LOCK["host1"]
CHARACTER_LOCK["fb-host2"] = CHARACTER_LOCK["host2"]


def _cast_prompt(cast: str) -> str:
    """Provider-mode character prompt lock for the selected cast."""
    who = CHARACTER_LOCK.get(cast, CHARACTER_LOCK["host1"])
    return ("Flat 2D cartoon animation style, bold clean outlines, "
            "cel shading. " + who +
            " Same character, same outfit in every scene. "
            "Vertical 9:16 composition. Scene: ")


def scene_prompt(cast: str, beat: dict, topic: str) -> str:
    """Full FB-style scene prompt for one beat (image or clip)."""
    action = beat.get("narration", "").strip()
    return (_cast_prompt(cast) +
            f"Full animated scene with a detailed background setting, "
            f"not a portrait, not a plain backdrop. {topic}: "
            f"{beat.get('overlay', '')}. {action} "
            "One clear action, expressive hand gesture, mouth open "
            "as if speaking to camera, character shown head to knees "
            "inside the scene. Flat 2D cartoon only — no 3D render, "
            "no CGI, no photorealism, no real faces, no text, "
            "no logos, no watermark, no extra limbs.")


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


def _overlay_on_image(image: Path, overlay: str, dest: Path) -> Path:
    """Bake the beat's short overlay text onto an AI scene image
    (bottom gold-on-dark panel, FB style; AI images carry no text)."""
    from PIL import Image, ImageDraw
    img = Image.open(image).convert("RGB")
    img = img.resize((1080, 1920), Image.LANCZOS) \
        if img.size != (1080, 1920) else img
    if overlay.strip():
        draw = ImageDraw.Draw(img, "RGBA")
        font = scenes._font(64)
        lines, line = [], ""
        for word in overlay.strip().split():
            trial = f"{line} {word}".strip()
            if draw.textlength(trial, font=font) > 940 and line:
                lines.append(line)
                line = word
            else:
                line = trial
        lines.append(line)
        panel_h = 70 + len(lines) * 78
        draw.rounded_rectangle([40, 1920 - panel_h - 60, 1040,
                                1920 - 60], radius=36,
                               fill=(10, 12, 22, 205),
                               outline=(255, 199, 64), width=4)
        y = 1920 - panel_h - 60 + 34
        for text in lines:
            w = draw.textlength(text, font=font)
            draw.text(((1080 - w) / 2, y), text, font=font,
                      fill=(255, 199, 64))
            y += 78
    img.save(dest, quality=92)
    return dest


def _image_to_clip(image: Path, seconds: float, dest: Path,
                   zoom_in: bool = True) -> Path:
    """Ken Burns motion on an AI scene image (alternate in/out)."""
    frames = int(seconds * 30)
    zoom = ("min(zoom+0.0012,1.18)" if zoom_in
            else "if(eq(on,1),1.18,max(zoom-0.0012,1.0))")
    _run(["ffmpeg", "-y", "-loop", "1", "-i", str(image),
          "-vf", (f"scale=1080:1920:force_original_aspect_ratio=increase,"
                  f"crop=1080:1920,zoompan=z='{zoom}'"
                  f":d={frames}:s=720x1280:fps=30"),
          "-t", str(seconds), "-an", "-c:v", "libx264",
          "-pix_fmt", "yuv420p", str(dest)])
    return dest


def _normalize_clip(src: Path, seconds: float, dest: Path) -> Path:
    """Provider clip -> exact beat length, 1080x1920, silent, TV range
    (also fixes rotated / odd-size provider output by crop-fill)."""
    _run(["ffmpeg", "-y", "-stream_loop", "-1", "-i", str(src),
          "-vf", ("scale=1080:1920:force_original_aspect_ratio=increase,"
                  "crop=1080:1920,fps=30,"
                  "scale=in_range=pc:out_range=tv,format=yuv420p"),
          "-t", str(seconds), "-an", "-c:v", "libx264",
          "-preset", "veryfast", "-crf", "20", str(dest)])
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
             cast: str = "fb-host1", ai_images: str = "auto",
             ai_video: str = "auto", seed: int | None = None,
             log=print) -> dict:
    cfg = cfg or Config.from_env()
    cast = cast if cast in scenes.CASTS else "fb-host1"
    out = Path(out_dir)
    work = out / "work"
    work.mkdir(parents=True, exist_ok=True)
    if seed is not None:
        cfg.seed = seed
    providers_used = cfg.summary()
    if demo:
        providers_used = {k: False for k in providers_used}
    video_provider = "" if demo else cfg.resolved_video_provider(ai_video)
    image_provider = "" if demo else cfg.resolved_image_provider(ai_images)
    if video_provider or image_provider:
        log(f"AI scenes: video={video_provider or '-'} "
            f"image={image_provider or '-'} (your keys, your limits; "
            f"seed {cfg.seed} for character consistency)")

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
        prompt = scene_prompt(scenes.resolve_cast(beat, cast), beat,
                              topic)
        done = False
        if mode == "moving" and video_provider:
            try:
                raw_clip = work / f"beat_{i:02d}_provider.mp4"
                providers.ai_video(cfg, video_provider, prompt,
                                   durations[i], raw_clip)
                _normalize_clip(raw_clip, durations[i], dest)
                done = True
                log(f"beat {i}: {video_provider} moving clip")
            except (providers.ProviderError, RuntimeError) as exc:
                log(f"beat {i}: {video_provider} failed ({exc}); "
                    f"trying image/local scene")
        if not done and image_provider:
            try:
                img = work / f"beat_{i:02d}.jpg"
                providers.ai_image(cfg, image_provider, prompt, img)
                framed = work / f"beat_{i:02d}_framed.jpg"
                _overlay_on_image(img, beat.get("overlay", ""), framed)
                _image_to_clip(framed, durations[i], dest,
                               zoom_in=(i % 2 == 0))
                done = True
                log(f"beat {i}: {image_provider} AI scene + ken burns")
            except (providers.ProviderError, RuntimeError) as exc:
                log(f"beat {i}: {image_provider} failed ({exc}); "
                    f"local scene")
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
        "ai_video_provider": video_provider or None,
        "ai_image_provider": image_provider or None,
        "seed": cfg.seed,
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
