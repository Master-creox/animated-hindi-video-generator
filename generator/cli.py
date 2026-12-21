"""Command line: python -m generator --topic "..." --field motivation"""
from __future__ import annotations

import argparse
import json
import shutil
import sys

from .config import Config
from .pipeline import generate
from .templates import FIELDS


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="generator",
        description="Standalone animated Hindi video generator. "
                    "No keys = offline animated demo; your keys = your limits.")
    parser.add_argument("--topic", required=True, help="video topic")
    parser.add_argument("--field", default="general", choices=FIELDS)
    parser.add_argument("--mode", default="moving",
                        choices=["moving", "images"])
    parser.add_argument("--out", default="outputs/video",
                        help="output directory")
    parser.add_argument("--demo", action="store_true",
                        help="force offline demo even if keys are set")
    parser.add_argument("--beat-seconds", type=float, default=5.0)
    parser.add_argument("--character", default="auto",
                        choices=["auto", "pixabay", "local", "none"],
                        help="2D character clip source (docs/pixabay-characters.md)")
    parser.add_argument("--env", default=".env", help=".env file path")
    parser.add_argument("--roleplay", action="store_true",
                        help="host/guest/villain dialogue with per-character voices")
    parser.add_argument("--script", default=None,
                        help="dialogue script file ([Overlay] SPEAKER: line)")
    parser.add_argument("--voice", default="auto",
                        choices=["auto", "edge", "piper", "none"],
                        help="free voice engine (docs/free-voices-roleplay.md)")
    args = parser.parse_args(argv)

    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            print(f"error: {tool} not found on PATH", file=sys.stderr)
            return 2
    cfg = Config.from_env(args.env)
    print(f"providers configured: {cfg.summary()}"
          f"{' (demo forced)' if args.demo else ''}")
    try:
        meta = generate(args.topic, field=args.field, mode=args.mode,
                        out_dir=args.out, demo=args.demo,
                        beat_seconds=args.beat_seconds, cfg=cfg,
                        character=args.character, roleplay=args.roleplay,
                        script_file=args.script, voice=args.voice)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({k: meta[k] for k in
                      ("video", "poster", "demo", "script_source",
                       "voice_source", "beats")}, ensure_ascii=False))
    print("\nCaption:\n" + meta["caption"])
    print("\nPin:\n" + meta["pin"])
    return 0
