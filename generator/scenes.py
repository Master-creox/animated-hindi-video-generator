"""Offline animated scene renderer (no keys, no network).

Every beat is genuinely moving: sunrise climbs, hills parallax, the
cartoon host walks and bobs, particles drift, and the progress bar
advances. Frames are drawn with Pillow at 720x1280 and piped to ffmpeg,
which upscales to the final 1080x1920.
"""
from __future__ import annotations

import math
import random
import subprocess
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 720, 1280, 15

_PALETTES = {
    "sunrise": ((25, 35, 80), (255, 150, 60)),
    "problem": ((35, 30, 60), (120, 70, 90)),
    "point": ((15, 45, 70), (40, 140, 160)),
    "example": ((20, 60, 45), (90, 190, 120)),
    "lesson": ((60, 40, 15), (230, 170, 60)),
    "end": ((20, 20, 25), (212, 175, 55)),
}
_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
]


def _font(size: int):
    for path in _FONT_CANDIDATES:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _host(draw: ImageDraw.ImageDraw, cx: float, ground: float, t: float):
    """Flat 2D cartoon host: black coat, glasses, clean-shaven, walking."""
    bob = math.sin(t * math.pi * 4) * 8
    swing = math.sin(t * math.pi * 4) * 26
    head_r = 52
    head_y = ground - 330 + bob
    # legs
    draw.line([(cx, ground - 150 + bob), (cx - 34 + swing, ground)],
              fill=(30, 30, 40), width=20)
    draw.line([(cx, ground - 150 + bob), (cx + 34 - swing, ground)],
              fill=(30, 30, 40), width=20)
    # coat body
    draw.polygon([(cx - 62, ground - 130 + bob), (cx + 62, ground - 130 + bob),
                  (cx + 44, head_y + head_r + 6), (cx - 44, head_y + head_r + 6)],
                 fill=(18, 18, 24), outline=(212, 175, 55), width=4)
    draw.line([(cx, head_y + head_r + 8), (cx, ground - 140 + bob)],
              fill=(212, 175, 55), width=5)
    # arms swinging
    draw.line([(cx - 48, head_y + head_r + 30), (cx - 92, ground - 190 - swing)],
              fill=(18, 18, 24), width=18)
    draw.line([(cx + 48, head_y + head_r + 30), (cx + 92, ground - 190 + swing)],
              fill=(18, 18, 24), width=18)
    # head + hair + glasses
    draw.ellipse([cx - head_r, head_y - head_r, cx + head_r, head_y + head_r],
                 fill=(240, 200, 165))
    draw.pieslice([cx - head_r, head_y - head_r - 6, cx + head_r, head_y + 18],
                  180, 360, fill=(25, 20, 18))
    for dx in (-24, 24):
        draw.ellipse([cx + dx - 19, head_y - 14, cx + dx + 19, head_y + 16],
                     outline=(15, 15, 15), width=5)
        draw.ellipse([cx + dx - 4, head_y - 3, cx + dx + 4, head_y + 5],
                     fill=(15, 15, 15))
    draw.line([(cx - 5, head_y), (cx + 5, head_y)], fill=(15, 15, 15), width=5)
    draw.arc([cx - 18, head_y + 12, cx + 18, head_y + 38], 15, 165,
             fill=(150, 80, 60), width=4)


def render_frame(beat: dict, topic: str, t: float, index: int,
                 total: int, seed: int) -> Image.Image:
    """t in [0,1] within the beat; index/total for the progress bar."""
    top, bottom = _PALETTES.get(beat.get("scene", ""), _PALETTES["point"])
    img = Image.new("RGB", (W, H))
    draw = ImageDraw.Draw(img, "RGBA")
    for y in range(0, H, 4):
        draw.rectangle([0, y, W, y + 4], fill=_lerp(top, bottom, y / H))
    rng = random.Random(seed)
    # drifting particles / stars
    for _ in range(46):
        x = (rng.random() * W + t * rng.choice([-40, 55, 80])) % W
        y = (rng.random() * H * 0.75 - t * 60) % (H * 0.8)
        r = rng.choice([2, 3, 4])
        draw.ellipse([x - r, y - r, x + r, y + r], fill=(255, 240, 200, 170))
    # sun climbing
    sun_x, sun_y = W * 0.78, H * (0.42 - 0.20 * t)
    for r, alpha in ((120, 40), (92, 70), (66, 255)):
        draw.ellipse([sun_x - r, sun_y - r, sun_x + r, sun_y + r],
                     fill=(255, 205, 90, alpha))
    # parallax hills
    for layer, (base, amp, shade) in enumerate(
            [(0.80, 34, 0.55), (0.88, 26, 0.35), (0.96, 18, 0.18)]):
        pts = [(0, H)]
        for x in range(0, W + 20, 20):
            y = H * base + math.sin((x + t * (60 + layer * 70)) / 130.0) * amp
            pts.append((x, y))
        pts.append((W, H))
        draw.polygon(pts, fill=_lerp(bottom, (8, 10, 14), 1 - shade))
    ground = H * 0.93
    cx = W * (0.28 + 0.44 * t)          # host walks across the scene
    _host(draw, cx, ground, t)
    # overlay text (short, big) + narration caption strip
    overlay = beat.get("overlay", "")
    font_big = _font(64)
    tw = draw.textlength(overlay, font=font_big)
    draw.rounded_rectangle([(W - tw) / 2 - 26, 86, (W + tw) / 2 + 26, 182],
                           radius=24, fill=(0, 0, 0, 150))
    draw.text(((W - tw) / 2, 104), overlay, font=font_big, fill=(255, 215, 90))
    font_cap = _font(34)
    lines = textwrap.wrap(beat.get("narration", ""), width=34)[:4]
    strip_h = 30 + len(lines) * 44
    draw.rectangle([0, H - strip_h - 26, W, H - 26], fill=(0, 0, 0, 165))
    for i, line in enumerate(lines):
        lw = draw.textlength(line, font=font_cap)
        draw.text(((W - lw) / 2, H - strip_h - 8 + i * 44), line,
                  font=font_cap, fill=(255, 255, 255))
    # topic + progress
    font_small = _font(28)
    draw.text((28, 34), topic[:38], font=font_small, fill=(255, 255, 255, 220))
    frac = (index + t) / max(total, 1)
    draw.rectangle([0, H - 14, W, H], fill=(255, 255, 255, 60))
    draw.rectangle([0, H - 14, W * frac, H], fill=(212, 175, 55))
    return img


def render_beat_clip(beat: dict, topic: str, index: int, total: int,
                     seconds: float, dest: Path) -> Path:
    """Render one moving beat clip (720x1280, silent) via ffmpeg pipe."""
    frames = max(int(seconds * FPS), 1)
    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30",
           str(dest)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for f in range(frames):
            img = render_frame(beat, topic, f / frames, index, total,
                               seed=index * 97 + 13)
            proc.stdin.write(img.tobytes())
    finally:
        proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg failed rendering beat {index}")
    return dest


def make_poster(topic: str, beat: dict, dest: Path) -> Path:
    img = render_frame(beat, topic, 0.55, 0, 1, seed=7).resize((1080, 1350))
    draw = ImageDraw.Draw(img, "RGBA")
    font = _font(72)
    for i, line in enumerate(textwrap.wrap(topic, width=20)[:3]):
        tw = draw.textlength(line, font=font)
        draw.text(((1080 - tw) / 2, 120 + i * 88), line, font=font,
                  fill=(255, 215, 90), stroke_width=3, stroke_fill=(0, 0, 0))
    img.save(dest, quality=90)
    return dest
