#!/usr/bin/env python3
"""Assemble moving scene clips + one audio file into a vertical MP4.

Clips (filename order) are normalised to 1080x1920, 30fps, H.264 yuv420p
TV range, concatenated, and trimmed to the narration length. If the clips
run shorter than the audio, the last frame is held (tpad) so narration is
never cut.

Standard library only; requires ffmpeg and ffprobe on PATH.

Example:
    python3 assemble_clips.py --clips clips/ --audio voice.mp3 --output video.mp4
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

CLIP_EXTS = {".mp4", ".mov", ".webm", ".mkv"}
WIDTH, HEIGHT, FPS = 1080, 1920, 30


def probe_duration(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json",
         "-show_format", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(json.loads(out.stdout)["format"]["duration"])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--clips", required=True, help="Directory of scene clips")
    parser.add_argument("--audio", required=True, help="Voiceover audio file")
    parser.add_argument("--output", required=True, help="Output MP4 path")
    args = parser.parse_args()

    clip_dir = Path(args.clips)
    audio = Path(args.audio)
    clips = sorted(p for p in clip_dir.iterdir()
                   if p.is_file() and p.suffix.lower() in CLIP_EXTS)
    if not clips:
        print(f"error: no clips found in {clip_dir}", file=sys.stderr)
        return 1
    if not audio.is_file():
        print(f"error: audio not found: {audio}", file=sys.stderr)
        return 1

    audio_seconds = probe_duration(audio)
    clips_seconds = sum(probe_duration(c) for c in clips)

    inputs: list[str] = []
    for clip in clips:
        inputs += ["-i", str(clip)]
    inputs += ["-i", str(audio)]
    audio_index = len(clips)

    norm = (
        f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=decrease,"
        f"pad={WIDTH}:{HEIGHT}:(ow-iw)/2:(oh-ih)/2,"
        f"fps={FPS},setsar=1,scale=in_range=pc:out_range=tv,format=yuv420p,"
        f"setparams=range=tv"
    )
    filters = [f"[{i}:v]{norm}[v{i}]" for i in range(len(clips))]
    concat_inputs = "".join(f"[v{i}]" for i in range(len(clips)))
    filters.append(
        f"{concat_inputs}concat=n={len(clips)}:v=1:a=0,"
        f"tpad=stop_mode=clone:stop_duration={max(audio_seconds, 1):.3f},"
        f"trim=duration={audio_seconds:.3f},setpts=PTS-STARTPTS[vout]"
    )

    cmd = [
        "ffmpeg", "-y", *inputs,
        "-filter_complex", ";".join(filters),
        "-map", "[vout]", "-map", f"{audio_index}:a",
        "-c:v", "libx264", "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-color_range", "tv", "-r", str(FPS),
        "-bsf:v", "h264_metadata=video_full_range_flag=0",
        "-c:a", "aac", "-b:a", "160k",
        "-t", f"{audio_seconds:.3f}", "-movflags", "+faststart",
        str(args.output),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(result.stderr[-3000:], file=sys.stderr)
        return result.returncode

    print(f"wrote {args.output} ({len(clips)} clips, {clips_seconds:.2f}s of "
          f"clips, audio {audio_seconds:.2f}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
