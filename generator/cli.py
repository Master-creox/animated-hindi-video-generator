"""Command line: python -m generator --topic "..." --field motivation"""
from __future__ import annotations

import argparse
import json
import shutil
import sys

from .config import Config
from .pipeline import generate
from .scenes import CAST_NAMES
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
    parser.add_argument("--cast", default="fb-host1", choices=CAST_NAMES,
                        help="drawn/FB character: fb-host1 (default, "
                             "bundled cartoon black coat + glasses), "
                             "fb-host2 (bundled curly neon hoodie), "
                             "host1/host2 (drawn), guest, villain; "
                             "roleplay shows the speaker")
    parser.add_argument("--character", default="auto",
                        choices=["auto", "pixabay", "local", "none"]
                        + CAST_NAMES,
                        help="2D character clip source (docs/pixabay-"
                             "characters.md); a cast name here is an "
                             "alias for --cast")
    parser.add_argument("--env", default=".env", help=".env file path")
    parser.add_argument("--roleplay", action="store_true",
                        help="host/guest/villain dialogue with per-character voices")
    parser.add_argument("--script", default=None,
                        help="dialogue script file ([Overlay] SPEAKER: line)")
    parser.add_argument("--ai-images", default="auto",
                        choices=["auto", "pollinations", "huggingface",
                                 "generic", "none"],
                        help="AI scene images per beat: pollinations "
                             "(free, no key, slow), huggingface "
                             "(HF_TOKEN), generic (IMAGE_API_URL); "
                             "auto = configured key only "
                             "(docs/provider-setup.md)")
    parser.add_argument("--ai-video", default="auto",
                        choices=["auto", "agnes", "fal", "replicate",
                                 "generic", "none"],
                        help="AI moving clips per beat: agnes (free-"
                             "trial key), fal / replicate (paid), "
                             "generic (VIDEO_API_URL); auto = "
                             "configured key only")
    parser.add_argument("--seed", type=int, default=None,
                        help="character-consistency seed (default 42 "
                             "or GENERATOR_SEED)")
    parser.add_argument("--voice", default="auto",
                        choices=["auto", "edge", "piper", "none"],
                        help="free voice engine (docs/free-voices-roleplay.md)")
    args = parser.parse_args(argv)

    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            print(f"error: {tool} not found on PATH", file=sys.stderr)
            return 2
    if args.character in CAST_NAMES:  # --character host2 alias
        args.cast, args.character = args.character, "none"
    cfg = Config.from_env(args.env)
    print(f"providers configured: {cfg.summary()}"
          f"{' (demo forced)' if args.demo else ''}")
    try:
        meta = generate(args.topic, field=args.field, mode=args.mode,
                        out_dir=args.out, demo=args.demo,
                        beat_seconds=args.beat_seconds, cfg=cfg,
                        character=args.character, roleplay=args.roleplay,
                        script_file=args.script, voice=args.voice,
                        cast=args.cast, ai_images=args.ai_images,
                        ai_video=args.ai_video, seed=args.seed)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({k: meta[k] for k in
                      ("video", "poster", "demo", "script_source",
                       "voice_source", "beats")}, ensure_ascii=False))
    print("\nCaption:\n" + meta["caption"])
    print("\nPin:\n" + meta["pin"])
    return 0
