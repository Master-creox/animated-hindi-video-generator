#!/usr/bin/env python3
"""Assemble scene images + one audio file into a vertical 1080x1920 MP4.

Images are shown in filename order, each for an equal share of the audio
duration, scaled and padded (never stretched) to 1080x1920. Output is
H.264 yuv420p with TV (limited) range.

Standard library only; requires ffmpeg and ffprobe on PATH.

Example:
    python3 assemble_slides.py --images scenes/ --audio voice.mp3 --output video.mp4
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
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
    parser.add_argument("--images", required=True, help="Directory of scene images")
    parser.add_argument("--audio", required=True, help="Voiceover audio file")
    parser.add_argument("--output", required=True, help="Output MP4 path")
    parser.add_argument("--seconds-per-image", type=float, default=0.0,
                        help="Fixed seconds per image (default: split audio evenly)")
    args = parser.parse_args()

    image_dir = Path(args.images)
    audio = Path(args.audio)
    images = sorted(p for p in image_dir.iterdir()
                    if p.is_file() and p.suffix.lower() in IMAGE_EXTS)
    if not images:
        print(f"error: no images found in {image_dir}", file=sys.stderr)
        return 1
    if not audio.is_file():
        print(f"error: audio not found: {audio}", file=sys.stderr)
        return 1

    audio_seconds = probe_duration(audio)
    per_image = args.seconds_per_image or (audio_seconds / len(images))

    # Concat demuxer list; repeat the last image so its duration is honoured.
    list_file = Path(args.output).with_suffix(".concat.txt")
    lines = []
    for image in images:
        lines.append(f"file '{image.resolve()}'")
        lines.append(f"duration {per_image:.3f}")
    lines.append(f"file '{images[-1].resolve()}'")
    list_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

    vf = (
        f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=decrease,"
        f"pad={WIDTH}:{HEIGHT}:(ow-iw)/2:(oh-ih)/2,"
        f"fps={FPS},scale=in_range=pc:out_range=tv,format=yuv420p"
    )
    cmd = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0", "-i", str(list_file),
        "-i", str(audio),
        "-vf", vf,
        "-c:v", "libx264", "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-color_range", "tv",
        "-c:a", "aac", "-b:a", "160k",
        "-shortest", "-movflags", "+faststart",
        str(args.output),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    list_file.unlink(missing_ok=True)
    if result.returncode != 0:
        print(result.stderr[-3000:], file=sys.stderr)
        return result.returncode

    print(f"wrote {args.output} "
          f"({len(images)} images, {per_image:.2f}s each, audio {audio_seconds:.2f}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
