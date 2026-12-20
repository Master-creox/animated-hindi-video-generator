#!/usr/bin/env python3
"""Verify a finished safety video with ffprobe.

Checks duration, resolution, video codec and pixel format, and prints a
JSON summary. Exit code 0 = pass, 1 = a check failed, 2 = probe error.

Standard library only; requires ffprobe on PATH.

Example:
    python3 check_video.py video.mp4
    python3 check_video.py video.mp4 --min-seconds 45 --max-seconds 65
"""
import argparse
import json
import subprocess
import sys


def probe(path: str) -> dict:
    out = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json",
         "-show_format", "-show_streams", path],
        capture_output=True, text=True,
    )
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip() or "ffprobe failed")
    return json.loads(out.stdout)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", help="MP4 file to check")
    parser.add_argument("--width", type=int, default=1080)
    parser.add_argument("--height", type=int, default=1920)
    parser.add_argument("--min-seconds", type=float, default=0.0)
    parser.add_argument("--max-seconds", type=float, default=0.0,
                        help="0 = no upper limit")
    args = parser.parse_args()

    try:
        data = probe(args.video)
    except (RuntimeError, json.JSONDecodeError) as exc:
        print(json.dumps({"file": args.video, "ok": False, "error": str(exc)}))
        return 2

    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), {})
    audio = next((s for s in streams if s.get("codec_type") == "audio"), {})
    duration = float(data.get("format", {}).get("duration", 0.0))

    checks = {
        "resolution": video.get("width") == args.width
                      and video.get("height") == args.height,
        "video_codec_h264": video.get("codec_name") == "h264",
        "pixel_format_yuv420p": video.get("pix_fmt") == "yuv420p",
        "has_audio": bool(audio),
        "duration_min": duration >= args.min_seconds,
        "duration_max": args.max_seconds == 0 or duration <= args.max_seconds,
    }
    summary = {
        "file": args.video,
        "ok": all(checks.values()),
        "duration_seconds": round(duration, 2),
        "width": video.get("width"),
        "height": video.get("height"),
        "video_codec": video.get("codec_name"),
        "pixel_format": video.get("pix_fmt"),
        "color_range": video.get("color_range"),
        "audio_codec": audio.get("codec_name"),
        "checks": checks,
    }
    print(json.dumps(summary, indent=2))
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
