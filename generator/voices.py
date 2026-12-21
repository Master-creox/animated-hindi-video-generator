"""Free voice-overs with per-character voices (roleplay mode).

Note on Pixabay "voice over" search results: those are stock clips of
people recording voice-overs — they cannot speak our script. For script
dialogue we use free TTS instead, no API key needed:

- edge-tts (optional, `pip install edge-tts`): free Microsoft Edge
  neural voices, incl. Hindi hi-IN-MadhurNeural (male) and
  hi-IN-SwaraNeural (female). Needs internet, no key.
- Piper (optional, fully offline): local neural TTS; user downloads a
  Hindi voice model (.onnx) and points PIPER_MODEL_<SPEAKER> at it.

Each speaker (host / guest / villain / narrator) maps to a distinct
voice + pitch/rate, so a scam-caller roleplay sounds like two people.
If neither is available the pipeline falls back to the labelled demo
music bed — it never fakes a voice.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

SPEAKERS = ("host", "guest", "villain", "narrator")

# speaker -> (edge-tts voice, rate, pitch)
EDGE_VOICES = {
    "host": ("hi-IN-MadhurNeural", "+8%", "+0Hz"),
    "narrator": ("hi-IN-MadhurNeural", "+0%", "+0Hz"),
    "guest": ("hi-IN-SwaraNeural", "+4%", "+0Hz"),
    "villain": ("hi-IN-MadhurNeural", "-6%", "-32Hz"),
}


class VoiceError(RuntimeError):
    pass


def parse_script(text: str) -> list[dict]:
    """Parse a dialogue script into beats.

    Format, one beat per line (overlay optional):
        [Alarm Baja] HOST: Hi, main Aakash, aapka dost.
        VILLAIN: Main bank se bol raha hun, OTP batao!
        GUEST: Ruko, pehle socho.
    Lines without a speaker tag belong to the host.
    """
    beats = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        overlay = ""
        m = re.match(r"\[([^\]]+)\]\s*(.*)", line)
        if m:
            overlay, line = m.group(1).strip(), m.group(2).strip()
        speaker = "host"
        m = re.match(r"(HOST|GUEST|VILLAIN|NARRATOR)\s*:\s*(.*)", line, re.I)
        if m:
            speaker, line = m.group(1).lower(), m.group(2).strip()
        if line:
            beats.append({"overlay": overlay or speaker.title(),
                          "narration": line, "speaker": speaker,
                          "scene": "point"})
    if not beats:
        raise VoiceError("script file has no dialogue lines")
    return beats


def edge_available() -> bool:
    try:
        import edge_tts  # noqa: F401
        return True
    except ImportError:
        return shutil.which("edge-tts") is not None


def piper_model(speaker: str) -> str:
    return os.environ.get(f"PIPER_MODEL_{speaker.upper()}",
                          os.environ.get("PIPER_MODEL", ""))


def piper_available(speaker: str = "host") -> bool:
    return bool(shutil.which("piper") and piper_model(speaker)
                and Path(piper_model(speaker)).exists())


def synth_edge(text: str, speaker: str, dest: Path) -> Path:
    voice, rate, pitch = EDGE_VOICES.get(speaker, EDGE_VOICES["host"])
    try:
        import asyncio

        import edge_tts

        async def _run():
            await edge_tts.Communicate(
                text, voice, rate=rate, pitch=pitch).save(str(dest))

        asyncio.run(_run())
    except ImportError:
        proc = subprocess.run(
            ["edge-tts", "--voice", voice, f"--rate={rate}",
             f"--pitch={pitch}", "--text", text,
             "--write-media", str(dest)],
            capture_output=True, text=True, timeout=120)
        if proc.returncode != 0:
            raise VoiceError(f"edge-tts failed: {proc.stderr[-300:]}")
    except Exception as exc:
        raise VoiceError(f"edge-tts failed: {exc}") from exc
    if not dest.exists() or dest.stat().st_size == 0:
        raise VoiceError("edge-tts produced no audio")
    return dest


def synth_piper(text: str, speaker: str, dest_wav: Path) -> Path:
    model = piper_model(speaker)
    if not model:
        raise VoiceError(f"no Piper model configured for {speaker}")
    proc = subprocess.run(
        ["piper", "--model", model, "--output_file", str(dest_wav)],
        input=text, capture_output=True, text=True, timeout=180)
    if proc.returncode != 0 or not dest_wav.exists():
        raise VoiceError(f"piper failed: {proc.stderr[-300:]}")
    return dest_wav


def synth(text: str, speaker: str, dest: Path, engine: str = "auto") -> str:
    """Synthesize one line; returns the engine actually used."""
    speaker = speaker if speaker in SPEAKERS else "host"
    errors = []
    if engine in ("auto", "piper") and piper_available(speaker):
        try:
            synth_piper(text, speaker, dest.with_suffix(".wav"))
            _to_mp3(dest.with_suffix(".wav"), dest)
            return "piper (offline, free)"
        except VoiceError as exc:
            errors.append(str(exc))
            if engine == "piper":
                raise
    if engine in ("auto", "edge") and edge_available():
        synth_edge(text, speaker, dest)
        return "edge-tts (free, no key)"
    raise VoiceError(
        "no free voice engine available — install edge-tts "
        "(`pip install edge-tts`) or configure Piper models. "
        + "; ".join(errors))


def _to_mp3(src: Path, dest: Path) -> None:
    proc = subprocess.run(
        ["ffmpeg", "-y", "-i", str(src), "-c:a", "libmp3lame", str(dest)],
        capture_output=True, text=True)
    if proc.returncode != 0:
        raise VoiceError(f"ffmpeg mp3 convert failed: {proc.stderr[-300:]}")
