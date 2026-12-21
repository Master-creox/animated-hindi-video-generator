"""Offline FB-style animated scene renderer (no keys, no network).

Rich flat-2D cartoon scenes drawn with Pillow at native 1080x1920:
a big expressive drawn character with per-beat poses — pick with
``--cast``: host1 (black coat, gold trim, glasses, clean-shaven),
host2 (curly hair, neon hoodie, no glasses), guest (female, long
hair, kurta + dupatta) or villain (dark hood). Roleplay beats show
the speaking character. Detailed props (bed, ringing alarm clock, phone,
desk, calendar, stairs, wall clock, trophy), layered room/outdoor
backgrounds, a speech bubble, big readable overlay + narration panels
and progress dots. Every beat moves: the character's mouth opens and
closes while speaking (synced to the voice track's amplitude when a
voice is present, rhythmic syllable pattern in demo mode) and the
whole body animates — bounce, sway, head tilt, squash-and-stretch,
walk-in entrance and arm-pose switching (wave/point/thumbs) inside
each beat — plus blinking, sunrise, clock hands, alarm shake,
drifting clouds and particles.
"""
from __future__ import annotations

import math
import random
import subprocess
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 20

GOLD = (255, 199, 64)
DARK = (16, 18, 28)
SKIN = (246, 205, 168)
COAT = (22, 24, 34)

# Drawn cast for the offline renderer (CLI: --cast). ``host`` beats in a
# roleplay use the selected host; guest/villain beats always show their
# own character so the speaker is visible on screen.
CASTS = {
    "host1": {
        "label": "Host 1 — black coat + glasses",
        "skin": SKIN, "hair": "sweep", "hair_color": (26, 21, 19),
        "glasses": True, "outfit": "coat",
        "main": COAT, "accent": GOLD, "pants": (34, 38, 54),
        "shoes": (24, 24, 30),
        "prompt": "young college student host in a plain black coat with "
                  "gold trim, glasses, clean-shaven",
    },
    "host2": {
        "label": "Host 2 — curly hair + neon hoodie",
        "skin": (238, 192, 152), "hair": "curly", "hair_color": (24, 20, 22),
        "glasses": False, "outfit": "hoodie",
        "main": (10, 148, 168), "accent": (64, 255, 196),
        "pants": (38, 52, 96), "shoes": (245, 247, 252),
        "prompt": "young college student host with curly black hair, "
                  "teal hoodie with neon green accents, no glasses, "
                  "clean-shaven",
    },
    "guest": {
        "label": "Guest — female, kurta + dupatta",
        "skin": (250, 214, 182), "hair": "long", "hair_color": (52, 32, 24),
        "glasses": False, "outfit": "kurta",
        "main": (168, 36, 84), "accent": (255, 199, 64),
        "pants": (24, 110, 116), "shoes": (120, 52, 40),
        "prompt": "young Indian woman guest with long dark hair, magenta "
                  "kurta and teal dupatta, gold earrings",
    },
    "villain": {
        "label": "Villain — dark hood",
        "skin": (226, 178, 140), "hair": "hood", "hair_color": (30, 24, 44),
        "glasses": False, "outfit": "cloak",
        "main": (38, 30, 56), "accent": (232, 64, 72),
        "pants": (24, 22, 34), "shoes": (16, 16, 22),
        "prompt": "shadowy scam-caller villain in a dark purple hood, "
                  "face half in shadow, red accents",
    },
    # Bundled FB-style character asset pack (our own generated cartoon
    # hosts, transparent PNGs in assets/characters/). Composited over
    # the rich scenes with bob/slide/scale animation; falls back to the
    # drawn host if an asset file is missing.
    "fb-host1": {
        "label": "FB Host 1 — cartoon black coat + glasses (asset pack)",
        "skin": SKIN, "hair": "sweep", "hair_color": (26, 21, 19),
        "glasses": True, "outfit": "coat",
        "main": COAT, "accent": GOLD, "pants": (34, 38, 54),
        "shoes": (24, 24, 30), "asset": "fb-host1", "fallback": "host1",
        "prompt": "young college student host in a plain black coat with "
                  "gold trim, glasses, clean-shaven",
    },
    "fb-host2": {
        "label": "FB Host 2 — cartoon curly + neon hoodie (asset pack)",
        "skin": (238, 192, 152), "hair": "curly", "hair_color": (24, 20, 22),
        "glasses": False, "outfit": "hoodie",
        "main": (10, 148, 168), "accent": (64, 255, 196),
        "pants": (38, 52, 96), "shoes": (245, 247, 252),
        "asset": "fb-host2", "fallback": "host2",
        "prompt": "young college student host with curly black hair, "
                  "teal hoodie with neon green accents, no glasses, "
                  "clean-shaven",
    },
}
CAST_NAMES = list(CASTS)


def resolve_cast(beat: dict, cast: str = "host1") -> str:
    """Character to draw for a beat (roleplay shows the speaker)."""
    cast = cast if cast in CASTS else "host1"
    speaker = str(beat.get("speaker", "")).lower()
    if speaker == "guest":
        return "guest"
    if speaker == "villain":
        return "villain"
    if speaker in ("host", "narrator"):
        return cast if cast in ("host1", "host2", "fb-host1", "fb-host2") \
            else "host1"
    return cast


# ------------------------------------------------- FB character assets
_ASSET_DIR = Path(__file__).resolve().parent.parent / "assets" / "characters"
# beat pose -> preferred asset pose file suffix, in order
_ASSET_POSES = {
    "wave": ["wave", "point", "thumbs"],
    "point": ["point", "thumbs", "wave"],
    "stop": ["point", "wave", "thumbs"],
    "think": ["point", "wave", "thumbs"],
    "thumbs": ["thumbs", "wave", "point"],
    "both_up": ["thumbs", "wave", "point"],
    "walk": ["wave", "thumbs", "point"],
}
_asset_cache: dict = {}


def _asset_image(cast: str, pose: str):
    """Transparent FB host PNG for cast+pose, or None if not bundled."""
    found = _asset_with_key(cast, pose)
    return found[1] if found else None


def _asset_with_key(cast: str, pose: str):
    """(asset_key, image) for cast+pose, or None if not bundled."""
    prefix = CASTS.get(cast, {}).get("asset")
    if not prefix:
        return None
    for suffix in _ASSET_POSES.get(pose, ["wave"]):
        key = f"{prefix}-{suffix}"
        if key not in _asset_cache:
            path = _ASSET_DIR / f"{key}.png"
            b64 = _ASSET_DIR / f"{key}.png.b64"
            if path.exists():
                _asset_cache[key] = Image.open(path).convert("RGBA")
            elif b64.exists():
                # Assets ship as base64 text so they survive text-only
                # repo pushes; decoded in memory, no key/network needed.
                import base64
                import io
                raw = base64.b64decode(b64.read_text(encoding="ascii"))
                _asset_cache[key] = Image.open(io.BytesIO(raw)).convert("RGBA")
            else:
                _asset_cache[key] = None
        if _asset_cache[key] is not None:
            return key, _asset_cache[key]
    return None


# ------------------------------------------------------- talking mouth
# Calibrated mouth anchors on the bundled FB host PNGs, as fractions of
# the asset size: (center_x, center_y, mouth_width, skin_rgb). The
# animated mouth is drawn over the asset's painted mouth each frame.
_MOUTH_ANCHORS = {
    "fb-host1-wave": (0.614, 0.208, 0.160, (250, 182, 118)),
    "fb-host1-point": (0.656, 0.190, 0.100, (252, 190, 130)),
    "fb-host2-wave": (0.558, 0.192, 0.150, (251, 172, 110)),
    "fb-host2-thumbs": (0.502, 0.228, 0.190, (251, 178, 112)),
}


def rhythmic_mouth(phase: float) -> float:
    """Demo-mode mouth openness 0..1: syllable rhythm with phrase gaps.

    ``phase`` is seconds into the beat. Talks in ~0.9s phrases with a
    short closed-mouth pause, opening/closing like speech syllables.
    """
    phrase = phase % 1.15
    if phrase > 0.92:                       # pause between phrases
        return 0.0
    syllable = abs(math.sin(phase * math.pi * 7.0))
    wobble = 0.75 + 0.25 * math.sin(phase * math.pi * 2.3)
    return max(0.0, min(1.0, syllable * wobble))


def _draw_mouth_shape(draw, cx, cy, width, level, skin, lip=(150, 62, 52)):
    """Talking mouth at cx/cy: closed smile -> open with teeth+tongue."""
    level = max(0.0, min(1.0, level))
    w = width
    # skin patch hides the painted/static mouth underneath
    draw.ellipse([cx - w * 0.62, cy - w * 0.34, cx + w * 0.62, cy + w * 0.40],
                 fill=skin)
    if level < 0.12:                        # closed: smile line
        draw.arc([cx - w * 0.42, cy - w * 0.30, cx + w * 0.42, cy + w * 0.28],
                 15, 165, fill=lip, width=max(3, int(w * 0.07)))
        return
    open_h = w * (0.16 + 0.52 * level)      # jaw drops with level
    draw.ellipse([cx - w * 0.44, cy - w * 0.16,
                  cx + w * 0.44, cy - w * 0.16 + open_h],
                 fill=(122, 34, 38), outline=lip,
                 width=max(3, int(w * 0.05)))
    # upper teeth
    teeth_h = min(open_h * 0.42, w * 0.20)
    draw.pieslice([cx - w * 0.40, cy - w * 0.16,
                   cx + w * 0.40, cy - w * 0.16 + teeth_h * 2],
                  0, 180, fill=(255, 255, 255))
    if level > 0.45:                        # tongue when wide open
        draw.ellipse([cx - w * 0.26, cy + open_h * 0.42,
                       cx + w * 0.26, cy - w * 0.16 + open_h * 0.98],
                      fill=(232, 110, 120))


def _pose_at(pose: str, phase: float) -> str:
    """Arm-pose switching inside a beat (walk keeps walking legs).

    The beat's own pose leads, then the character gestures through
    wave/point/thumbs and back, roughly every 1.1 seconds.
    """
    if pose == "walk":
        return pose
    gesture = {"wave": "point", "point": "wave", "stop": "point",
               "think": "point", "thumbs": "wave",
               "both_up": "thumbs"}.get(pose, "wave")
    slot = int(phase / 1.1) % 4
    return (pose, gesture, pose, "thumbs" if pose != "thumbs"
            else "wave")[slot]


def _body_motion(phase: float):
    """Whole-body motion for a frame: bounce/sway/tilt/squash/entrance.

    Returns (dx, dy, tilt_degrees, scale_x, scale_y). Entrance slides
    the character in from the left over the first ~0.7s with a hop.
    """
    bounce = -abs(math.sin(phase * math.pi * 3.4)) * 26
    sway = math.sin(phase * math.pi * 1.7) * 20
    tilt = math.sin(phase * math.pi * 1.7 + 0.6) * 3.2
    squash = math.sin(phase * math.pi * 6.8) * 0.022
    enter = min(1.0, phase / 0.7)
    ease = 1 - (1 - enter) ** 3
    dx = sway - (1 - ease) * 340
    dy = bounce - math.sin(ease * math.pi) * 46
    return dx, dy, tilt, 1 - squash, 1 + squash


def _draw_character(draw, img, cx, ground, t, pose, cast,
                    mouth=None, phase=None):
    """Draw cast at cx/ground with talking mouth + full-body motion.

    ``mouth`` is openness 0..1 (voice-amplitude synced when the
    pipeline supplies it; rhythmic demo pattern when None). ``phase``
    is seconds into the beat driving bounce/sway/tilt/pose switching.
    Returns a fresh Draw (paste invalidates the old one). Drawn casts
    (host1/host2/guest/villain) render vector-style; fb-host1/fb-host2
    paste the bundled cartoon PNG with an animated mouth overlay.
    """
    if phase is None:
        phase = t * 5.0
    if mouth is None:
        mouth = rhythmic_mouth(phase)
    pose = _pose_at(pose, phase)
    found = _asset_with_key(cast, pose)
    if found is None:
        _host(draw, cx, ground, t, pose,
              cast=CASTS.get(cast, {}).get("fallback", cast),
              mouth=mouth, phase=phase)
        return draw
    key, asset = found
    dx, dy, tilt, sx, sy = _body_motion(phase)
    height = int(920 * sy)
    width = round(asset.width * 920 / asset.height * sx)
    char = asset.resize((width, height), Image.LANCZOS)
    anchor = _MOUTH_ANCHORS.get(key)
    if anchor:                              # animated talking mouth
        fx, fy, fw, skin = anchor
        _draw_mouth_shape(ImageDraw.Draw(char, "RGBA"),
                          fx * width, fy * height, fw * width,
                          mouth, skin + (255,))
    if tilt:                                # head/body tilt
        char = char.rotate(tilt, resample=Image.BICUBIC, expand=True)
    # shadow shrinks as the body bounces up
    lift = max(0.0, -dy) / 72.0
    sh_w = 200 * (1 - 0.18 * lift)
    draw.ellipse([cx + dx - sh_w, ground - 28, cx + dx + sh_w, ground + 32],
                 fill=(0, 0, 0, int(95 - 35 * lift)))
    img.paste(char, (int(cx - char.width / 2 + dx),
                     int(ground - char.height + dy)), char)
    return ImageDraw.Draw(img, "RGBA")

_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",          # Akash's laptop
    "C:/Windows/Fonts/segoeuib.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
]
_font_cache: dict[int, ImageFont.FreeTypeFont] = {}


def _font(size: int):
    if size not in _font_cache:
        for path in _FONT_CANDIDATES:
            if Path(path).exists():
                _font_cache[size] = ImageFont.truetype(path, size)
                break
        else:
            _font_cache[size] = ImageFont.load_default()
    return _font_cache[size]


def _lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


_grad_cache: dict = {}


def _gradient(top, bottom) -> Image.Image:
    key = (top, bottom)
    if key not in _grad_cache:
        strip = Image.new("RGB", (1, 256))
        for y in range(256):
            strip.putpixel((0, y), _lerp(top, bottom, y / 255))
        _grad_cache[key] = strip.resize((W, H))
    return _grad_cache[key].copy()


def _wrap(draw, text, font, max_w):
    words, lines, cur = text.split(), [], ""
    for word in words:
        trial = f"{cur} {word}".strip()
        if draw.textlength(trial, font=font) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def _text_block(draw, text, cx, y, size, fill, max_w, line_gap=1.18,
                max_lines=4, stroke=0):
    font = _font(size)
    lines = _wrap(draw, text, font, max_w)[:max_lines]
    for i, line in enumerate(lines):
        tw = draw.textlength(line, font=font)
        draw.text((cx - tw / 2, y + i * size * line_gap), line, font=font,
                  fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
    return y + len(lines) * size * line_gap


# ---------------------------------------------------------------- props
def _sun(draw, x, y, r, t, rays=True):
    if rays:
        for i in range(12):
            a = math.radians(i * 30 + t * 40)
            draw.line([(x + math.cos(a) * (r + 14), y + math.sin(a) * (r + 14)),
                       (x + math.cos(a) * (r + 52), y + math.sin(a) * (r + 52))],
                      fill=(255, 205, 90, 200), width=10)
    for rr, alpha in ((r + 46, 45), (r + 24, 80), (r, 255)):
        draw.ellipse([x - rr, y - rr, x + rr, y + rr],
                     fill=(255, 208, 92, alpha))
    draw.ellipse([x - r * .62, y - r * .62, x + r * .62, y + r * .62],
                 fill=(255, 226, 140))


def _cloud(draw, x, y, s, alpha=235):
    for dx, dy, r in ((0, 0, 52), (58, 10, 40), (-58, 12, 42), (10, -26, 44)):
        draw.ellipse([x + (dx - r) * s, y + (dy - r) * s,
                      x + (dx + r) * s, y + (dy + r) * s],
                     fill=(255, 255, 255, alpha))


def _tree(draw, x, ground, s, sway):
    draw.rectangle([x - 13 * s, ground - 150 * s, x + 13 * s, ground],
                   fill=(92, 58, 34))
    for dx, dy, r, col in ((0, -230, 95, (34, 120, 62)),
                           (-70, -175, 68, (44, 142, 74)),
                           (72, -178, 70, (28, 105, 55)),
                           (0, -160, 78, (56, 160, 86))):
        draw.ellipse([x + (dx - r + sway) * s, ground + (dy - r) * s,
                      x + (dx + r + sway) * s, ground + (dy + r) * s], fill=col)


def _alarm_clock(draw, x, y, r, t, label="5:00"):
    shake = math.sin(t * math.pi * 14) * 7
    x += shake
    for sgn in (-1, 1):  # bells + legs
        bx, by = x + sgn * r * .78, y - r * .82
        draw.ellipse([bx - r * .34, by - r * .34, bx + r * .34, by + r * .34],
                     fill=GOLD, outline=(120, 84, 10), width=5)
        draw.line([(x + sgn * r * .55, y + r * .82),
                   (x + sgn * r * .8, y + r * 1.22)], fill=(60, 60, 70), width=13)
    for i in range(3):  # ringing arcs
        rr = r * (1.25 + i * .28) + math.sin(t * math.pi * 8) * 6
        draw.arc([x - rr, y - rr, x + rr, y + rr], 205, 250,
                 fill=(255, 120, 90), width=8)
        draw.arc([x - rr, y - rr, x + rr, y + rr], 290, 335,
                 fill=(255, 120, 90), width=8)
    draw.ellipse([x - r, y - r, x + r, y + r], fill=(232, 72, 72),
                 outline=(140, 30, 30), width=7)
    draw.ellipse([x - r * .82, y - r * .82, x + r * .82, y + r * .82],
                 fill=(255, 250, 238))
    for i in range(12):
        a = math.radians(i * 30)
        draw.ellipse([x + math.cos(a) * r * .68 - 5, y + math.sin(a) * r * .68 - 5,
                      x + math.cos(a) * r * .68 + 5, y + math.sin(a) * r * .68 + 5],
                     fill=(70, 70, 80))
    ha = math.radians(-60 + t * 30)      # hour hand ~5
    ma = math.radians(-90 + t * 360)     # minute hand spins
    draw.line([(x, y), (x + math.cos(ha) * r * .45, y + math.sin(ha) * r * .45)],
              fill=DARK, width=13)
    draw.line([(x, y), (x + math.cos(ma) * r * .66, y + math.sin(ma) * r * .66)],
              fill=(232, 72, 72), width=9)
    draw.ellipse([x - 11, y - 11, x + 11, y + 11], fill=DARK)
    _text_block(draw, label, x, y + r * 1.32, 54, (255, 255, 255), 300, stroke=2)


def _bed(draw, x, y, w, t):
    h = w * .34
    draw.rounded_rectangle([x, y - h * 1.55, x + w * .16, y + h * .4],
                           radius=26, fill=(110, 66, 38))          # headboard
    draw.rounded_rectangle([x, y, x + w, y + h], radius=30,
                           fill=(245, 245, 250), outline=(180, 185, 200), width=4)
    draw.rounded_rectangle([x + w * .06, y - h * .34, x + w * .34, y + h * .12],
                           radius=34, fill=(255, 255, 255),
                           outline=(190, 195, 210), width=4)        # pillow
    wave = math.sin(t * math.pi * 4) * 8
    draw.polygon([(x + w * .30, y - h * .1), (x + w, y - h * .16 + wave),
                  (x + w, y + h), (x + w * .30, y + h)],
                 fill=(64, 110, 210))                               # blanket
    draw.polygon([(x + w * .30, y - h * .1), (x + w * .46, y - h * .12),
                  (x + w * .46, y + h), (x + w * .30, y + h)],
                 fill=(255, 199, 64))
    for dx in (0.08, 0.9):
        draw.rectangle([x + w * dx, y + h, x + w * dx + 22, y + h + 58],
                       fill=(90, 54, 30))
    for i, s in enumerate((44, 60, 80)):                            # Zzz
        _text_block(draw, "Z", x + w * .2 + i * 52,
                    y - h * 1.15 - i * 62 + math.sin(t * 6 + i) * 8,
                    s, (190, 220, 255), 120, stroke=2)


def _phone(draw, x, y, w, t, screen_lines, tilt=0):
    h = w * 1.95
    vib = math.sin(t * math.pi * 16) * 4
    layer = Image.new("RGBA", (int(w * 1.7), int(h * 1.25)), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    ox, oy = w * .35, h * .1
    d.rounded_rectangle([ox, oy, ox + w, oy + h], radius=42, fill=(18, 18, 24),
                        outline=(90, 95, 110), width=5)
    d.rounded_rectangle([ox + 16, oy + 20, ox + w - 16, oy + h - 20],
                        radius=30, fill=(240, 246, 255))
    d.rounded_rectangle([ox + w * .36, oy + 30, ox + w * .64, oy + 52],
                        radius=11, fill=(18, 18, 24))
    yy = oy + 92
    for text, size, col in screen_lines:
        yy = _text_block(d, text, ox + w / 2, yy, size, col, w - 56) + 16
    d.ellipse([ox + w / 2 - 26, oy + h - 74, ox + w / 2 + 26, oy + h - 22],
              outline=(150, 155, 170), width=5)
    if tilt:
        layer = layer.rotate(tilt, resample=Image.BICUBIC, expand=True)
    return layer, (int(x + vib - layer.width / 2), int(y - layer.height / 2))


def _desk(draw, x, y, w, t):
    draw.rounded_rectangle([x, y, x + w, y + 34], radius=12, fill=(122, 76, 42))
    for dx in (26, w - 58):
        draw.rectangle([x + dx, y + 34, x + dx + 32, y + 250], fill=(96, 58, 32))
    # books stack
    bx = x + w * .08
    for i, col in enumerate(((232, 72, 72), (64, 140, 220), (72, 180, 110))):
        draw.rounded_rectangle([bx + i * 8, y - 44 - i * 42, bx + 190 + i * 8,
                                y - 6 - i * 42], radius=8, fill=col)
        draw.rectangle([bx + 18 + i * 8, y - 36 - i * 42, bx + 44 + i * 8,
                        y - 14 - i * 42], fill=(255, 255, 255))
    # lamp with glowing shade
    lx = x + w * .82
    glow = 90 + math.sin(t * math.pi * 2) * 12
    draw.ellipse([lx - glow, y - 330 - glow, lx + glow, y - 330 + glow],
                 fill=(255, 220, 130, 70))
    draw.line([(lx, y), (lx - 46, y - 210), (lx + 6, y - 300)],
              fill=(50, 52, 64), width=17)
    draw.polygon([(lx - 72, y - 268), (lx + 84, y - 268), (lx + 44, y - 368),
                  (lx - 32, y - 368)], fill=GOLD, outline=(140, 100, 16))
    draw.ellipse([lx - 62, y - 16, lx + 62, y + 8], fill=(50, 52, 64))
    # mug with steam
    mx = x + w * .52
    draw.rounded_rectangle([mx, y - 92, mx + 96, y], radius=14, fill=(240, 110, 70))
    draw.arc([mx + 70, y - 80, mx + 142, y - 16], 270, 90,
             fill=(240, 110, 70), width=13)
    for i in range(3):
        sx = mx + 22 + i * 26
        pts = [(sx + math.sin(t * 7 + i + k / 3) * 9, y - 112 - k * 22)
               for k in range(5)]
        draw.line(pts, fill=(255, 255, 255, 190), width=7)


def _calendar(draw, x, y, w, t):
    h = w * 1.08
    draw.rounded_rectangle([x, y, x + w, y + h], radius=24,
                           fill=(255, 255, 255), outline=(170, 175, 190), width=4)
    draw.rounded_rectangle([x, y, x + w, y + h * .24], radius=24, fill=(232, 72, 72))
    draw.rectangle([x, y + h * .16, x + w, y + h * .24], fill=(232, 72, 72))
    _text_block(draw, "7 DIN", x + w / 2, y + h * .035, 62, (255, 255, 255), w - 30)
    for r in range(3):
        for c in range(5):
            cx, cy = x + w * (.14 + c * .18), y + h * (.42 + r * .2)
            done = (r * 5 + c) < 3 + int(t * 4)
            draw.ellipse([cx - 30, cy - 30, cx + 30, cy + 30],
                         fill=(72, 190, 110) if done else (232, 236, 245))
            if done:
                draw.line([(cx - 15, cy), (cx - 4, cy + 13), (cx + 17, cy - 14)],
                          fill=(255, 255, 255), width=8)


def _stairs(draw, x, y, w, t):
    steps = 5
    sw, sh = w / steps, 74
    for i in range(steps):
        sx, sy = x + i * sw, y - i * sh
        draw.rectangle([sx, sy, sx + sw, y + 30],
                       fill=_lerp((52, 90, 160), (90, 170, 240), i / steps))
        draw.rectangle([sx, sy, sx + sw, sy + 16], fill=GOLD)
    _text_block(draw, "15 MIN", x + w * .5, y - steps * sh - 128, 58,
                (255, 255, 255), 340, stroke=2)


def _wall_clock(draw, x, y, r, t):
    draw.ellipse([x - r, y - r, x + r, y + r], fill=(255, 252, 244),
                 outline=(70, 52, 34), width=14)
    for i in range(12):
        a = math.radians(i * 30)
        big = i % 3 == 0
        draw.line([(x + math.cos(a) * r * .8, y + math.sin(a) * r * .8),
                   (x + math.cos(a) * r * .92, y + math.sin(a) * r * .92)],
                  fill=DARK, width=10 if big else 5)
    ha = math.radians(-60)
    ma = math.radians(-90 + t * 720)
    draw.line([(x, y), (x + math.cos(ha) * r * .5, y + math.sin(ha) * r * .5)],
              fill=DARK, width=15)
    draw.line([(x, y), (x + math.cos(ma) * r * .74, y + math.sin(ma) * r * .74)],
              fill=(232, 72, 72), width=10)
    draw.ellipse([x - 13, y - 13, x + 13, y + 13], fill=GOLD)


def _trophy(draw, x, y, s, t):
    bob = math.sin(t * math.pi * 4) * 10
    y += bob
    for sgn in (-1, 1):
        draw.arc([x + sgn * s * .55 - s * .42, y - s * .95,
                  x + sgn * s * .55 + s * .42, y - s * .1],
                 90 if sgn < 0 else 270, 270 if sgn < 0 else 90,
                 fill=GOLD, width=int(s * .13))
    draw.polygon([(x - s * .62, y - s * 1.15), (x + s * .62, y - s * 1.15),
                  (x + s * .4, y - s * .18), (x - s * .4, y - s * .18)],
                 fill=(255, 205, 70), outline=(160, 112, 14))
    draw.ellipse([x - s * .62, y - s * 1.28, x + s * .62, y - s * 1.02],
                 fill=(255, 226, 130), outline=(160, 112, 14), width=4)
    star = [(x + math.cos(math.radians(-90 + i * 72)) * s * .3,
             y - s * .66 + math.sin(math.radians(-90 + i * 72)) * s * .3)
            for i in range(5)]
    draw.polygon(star, fill=(255, 250, 225))
    draw.rectangle([x - s * .14, y - s * .18, x + s * .14, y + s * .22],
                   fill=(200, 150, 40))
    draw.rounded_rectangle([x - s * .52, y + s * .22, x + s * .52, y + s * .48],
                           radius=14, fill=(96, 58, 32))
    for i in range(10):  # sparkles
        a = t * 5 + i * 2.4
        sx, sy = x + math.cos(a) * s * 1.15, y - s * .7 + math.sin(a * 1.3) * s * .55
        draw.line([(sx - 16, sy), (sx + 16, sy)], fill=(255, 240, 170), width=6)
        draw.line([(sx, sy - 16), (sx, sy + 16)], fill=(255, 240, 170), width=6)


def _shield(draw, x, y, s, t):
    pulse = 1 + math.sin(t * math.pi * 4) * .03
    s *= pulse
    pts = [(x, y - s), (x + s * .78, y - s * .72), (x + s * .78, y + s * .1),
           (x, y + s), (x - s * .78, y + s * .1), (x - s * .78, y - s * .72)]
    draw.polygon(pts, fill=(36, 150, 96), outline=GOLD)
    draw.line([(x - s * .36, y), (x - s * .1, y + s * .3), (x + s * .42, y - s * .34)],
              fill=(255, 255, 255), width=int(s * .16))


# ---------------------------------------------------------------- host
_POSES = ["wave", "think", "point", "stop", "point", "walk", "thumbs", "both_up"]


def _arm(draw, sx, sy, ex, ey, bend=40, color=COAT, skin=SKIN):
    mx, my = (sx + ex) / 2, (sy + ey) / 2 + bend
    draw.line([(sx, sy), (mx, my), (ex, ey)], fill=color, width=52,
              joint="curve")
    draw.ellipse([ex - 34, ey - 34, ex + 34, ey + 34], fill=skin,
                 outline=(205, 160, 120), width=3)


def _host(draw, cx, ground, t, pose, cast="host1", mouth=None, phase=None):
    """Big expressive drawn character, ~860px tall. ground = feet y.

    cast: host1 black coat + glasses | host2 curly + neon hoodie |
    guest female kurta + dupatta | villain dark hood. Mouth opens with
    ``mouth`` (0..1); whole body bounces/sways/tilts with ``phase``.
    """
    st = CASTS.get(cast, CASTS["host1"])
    skin, main, accent = st["skin"], st["main"], st["accent"]
    if phase is None:
        phase = t * 5.0
    if mouth is None:
        mouth = rhythmic_mouth(phase)
    dx, dy, tilt, _sx, sy = _body_motion(phase)
    cx = cx + dx
    bob = dy
    walk = pose == "walk"
    swing = math.sin(phase * math.pi * 4.4) * 52 if walk else 0
    hip_y = ground - 330 * sy + bob
    shoulder_y = ground - 640 * sy + bob
    head_r = 118
    head_y = shoulder_y - 128
    hcx = cx + tilt * 7                     # head tilt shifts the head
    # shadow (shrinks as the body bounces up)
    lift = max(0.0, -dy) / 72.0
    sh_w = 190 * (1 - 0.18 * lift)
    draw.ellipse([cx - sh_w, ground - 26, cx + sh_w, ground + 30],
                 fill=(0, 0, 0, int(90 - 32 * lift)))
    # legs + shoes
    for sgn, sw in ((-1, swing), (1, -swing)):
        foot_x = cx + sgn * 78 + sw
        foot_y = ground + dy * 0.55 - (abs(sw) * .35 if walk else 0)
        knee = (cx + sgn * 66 + sw * .5, (hip_y + foot_y) / 2)
        draw.line([(cx + sgn * 46, hip_y), knee, (foot_x, foot_y - 18)],
                  fill=st["pants"], width=58, joint="curve")
        draw.rounded_rectangle([foot_x - 52, foot_y - 30, foot_x + 66, foot_y + 4],
                               radius=16, fill=st["shoes"])
        draw.rectangle([foot_x - 52, foot_y - 12, foot_x + 66, foot_y + 4],
                       fill=accent)
    # hair/hood mass behind the body (guest long hair, villain hood)
    if st["hair"] == "long":
        sway = math.sin(t * math.pi * 4) * 8
        draw.polygon([(cx - 132, head_y - 40), (cx + 132, head_y - 40),
                      (cx + 168 + sway, hip_y + 130),
                      (cx - 168 - sway, hip_y + 130)],
                     fill=st["hair_color"])
    if st["hair"] == "hood":
        draw.ellipse([cx - 172, head_y - 196, cx + 172, head_y + 210],
                     fill=st["hair_color"], outline=accent, width=6)
    # torso by outfit
    torso = [(cx - 168, ground - 190 + bob), (cx + 168, ground - 190 + bob),
             (cx + 128, shoulder_y), (cx - 128, shoulder_y)]
    if st["outfit"] == "coat":
        # long flared coat + shirt + lapels + belt
        draw.polygon(torso, fill=main, outline=accent)
        draw.polygon([(cx - 62, shoulder_y + 6), (cx + 62, shoulder_y + 6),
                      (cx + 34, hip_y + 60), (cx - 34, hip_y + 60)],
                     fill=(245, 247, 252))
        for sgn in (-1, 1):
            draw.polygon([(cx + sgn * 62, shoulder_y + 4),
                          (cx + sgn * 128, shoulder_y),
                          (cx + sgn * 44, shoulder_y + 190),
                          (cx, shoulder_y + 120)],
                         fill=(34, 38, 52), outline=accent)
        draw.line([(cx, shoulder_y + 120), (cx, ground - 200 + bob)],
                  fill=accent, width=7)
        for i in range(3):
            by = shoulder_y + 210 + i * 86
            draw.ellipse([cx - 11, by - 11, cx + 11, by + 11], fill=accent)
        draw.rectangle([cx - 140, hip_y + 34, cx + 140, hip_y + 76],
                       fill=(52, 36, 22))
        draw.rounded_rectangle([cx - 38, hip_y + 38, cx + 38, hip_y + 72],
                               radius=8, outline=accent, width=7)
    elif st["outfit"] == "hoodie":
        # hood resting behind neck + neon hoodie, pocket, drawstrings
        draw.ellipse([cx - 138, shoulder_y - 74, cx + 138, shoulder_y + 96],
                     fill=_lerp(main, (0, 0, 0), .28), outline=accent, width=6)
        draw.polygon(torso, fill=main, outline=accent)
        draw.polygon([(cx - 128, shoulder_y + 120), (cx + 128, shoulder_y + 120),
                      (cx + 140, shoulder_y + 196), (cx - 140, shoulder_y + 196)],
                     fill=_lerp(main, (255, 255, 255), .16))
        draw.line([(cx, shoulder_y + 16), (cx, ground - 206 + bob)],
                  fill=accent, width=9)                       # neon zip
        for sgn in (-1, 1):                                   # drawstrings
            sway = math.sin(t * math.pi * 6 + sgn) * 10
            draw.line([(cx + sgn * 40, shoulder_y + 34),
                       (cx + sgn * 52 + sway, shoulder_y + 150)],
                      fill=(245, 247, 252), width=11)
            draw.ellipse([cx + sgn * 52 + sway - 12, shoulder_y + 140,
                          cx + sgn * 52 + sway + 12, shoulder_y + 164],
                         fill=accent)
        draw.polygon([(cx - 104, hip_y + 6), (cx + 104, hip_y + 6),
                      (cx + 78, hip_y + 118), (cx - 78, hip_y + 118)],
                     fill=_lerp(main, (0, 0, 0), .18), outline=accent)
        draw.rectangle([cx - 152, ground - 232 + bob, cx + 152,
                        ground - 190 + bob], fill=_lerp(main, (0, 0, 0), .3))
    elif st["outfit"] == "kurta":
        # flared kurta + teal dupatta sash + gold border
        draw.polygon([(cx - 196, ground - 150 + bob),
                      (cx + 196, ground - 150 + bob),
                      (cx + 122, shoulder_y), (cx - 122, shoulder_y)],
                     fill=main, outline=accent)
        draw.polygon([(cx - 122, shoulder_y + 30), (cx - 34, shoulder_y),
                      (cx + 168, hip_y + 96), (cx + 96, hip_y + 150)],
                     fill=(24, 140, 148), outline=accent)     # dupatta
        draw.polygon([(cx - 52, shoulder_y + 4), (cx + 52, shoulder_y + 4),
                      (cx, shoulder_y + 96)], fill=skin)       # neckline
        draw.arc([cx - 56, shoulder_y - 6, cx + 56, shoulder_y + 104],
                 20, 160, fill=accent, width=9)
        for i in range(5):                                     # gold dots
            by = shoulder_y + 180 + i * 72
            for sgn in (-1, 1):
                draw.ellipse([cx + sgn * 96 - 10, by - 10,
                              cx + sgn * 96 + 10, by + 10], fill=accent)
        draw.rectangle([cx - 188, ground - 186 + bob, cx + 188,
                        ground - 150 + bob], fill=accent)
    else:  # cloak (villain)
        draw.polygon([(cx - 196, ground - 160 + bob),
                      (cx + 196, ground - 160 + bob),
                      (cx + 132, shoulder_y), (cx - 132, shoulder_y)],
                     fill=main, outline=accent)
        draw.polygon([(cx - 70, shoulder_y), (cx + 70, shoulder_y),
                      (cx + 30, hip_y + 80), (cx - 30, hip_y + 80)],
                     fill=(18, 16, 28))
        draw.line([(cx, shoulder_y + 60), (cx, ground - 196 + bob)],
                  fill=accent, width=8)
        draw.ellipse([cx - 30, shoulder_y + 150, cx + 30, shoulder_y + 210],
                     outline=accent, width=8)                  # pendant ring
        draw.rectangle([cx - 146, hip_y + 40, cx + 146, hip_y + 80],
                       fill=(14, 12, 22))
        draw.rounded_rectangle([cx - 36, hip_y + 44, cx + 36, hip_y + 76],
                               radius=8, outline=accent, width=7)
    # arms by pose
    ls, rs = (cx - 122, shoulder_y + 44), (cx + 122, shoulder_y + 44)
    wave = math.sin(t * math.pi * 10) * 42
    if pose == "wave":
        _arm(draw, *ls, cx - 238, hip_y + 30, color=main, skin=skin)
        _arm(draw, *rs, cx + 252 + wave, shoulder_y - 196, bend=-30, color=main, skin=skin)
    elif pose == "point":
        _arm(draw, *ls, cx - 230, hip_y + 40, color=main, skin=skin)
        _arm(draw, *rs, cx + 300, shoulder_y + 6 + math.sin(t * 9) * 12,
             bend=18, color=main, skin=skin)
    elif pose == "stop":
        _arm(draw, *ls, cx - 236, hip_y + 30, color=main, skin=skin)
        _arm(draw, *rs, cx + 238, shoulder_y - 40, bend=-16, color=main, skin=skin)
        hx, hy = cx + 238, shoulder_y - 40
        for i in range(4):
            draw.line([(hx - 24 + i * 16, hy - 26), (hx - 24 + i * 16, hy - 66)],
                      fill=skin, width=13)
    elif pose == "think":
        _arm(draw, *ls, cx - 226, hip_y + 36, color=main, skin=skin)
        _arm(draw, *rs, cx + 66, head_y + 96, bend=86, color=main, skin=skin)
    elif pose == "thumbs":
        _arm(draw, *ls, cx - 232, hip_y + 34, color=main, skin=skin)
        _arm(draw, *rs, cx + 246, shoulder_y + 66, bend=30, color=main, skin=skin)
        hx, hy = cx + 246, shoulder_y + 66
        draw.rounded_rectangle([hx - 15, hy - 92, hx + 17, hy - 30],
                               radius=15, fill=skin, outline=(205, 160, 120), width=3)
    elif pose == "both_up":
        bounce = abs(math.sin(t * math.pi * 6)) * 26
        _arm(draw, *ls, cx - 258, shoulder_y - 190 - bounce, bend=-26, color=main, skin=skin)
        _arm(draw, *rs, cx + 258, shoulder_y - 190 - bounce, bend=-26, color=main, skin=skin)
    elif walk:
        _arm(draw, *ls, cx - 224, hip_y + 10 - swing * .8, color=main, skin=skin)
        _arm(draw, *rs, cx + 224, hip_y + 10 + swing * .8, color=main, skin=skin)
    else:
        _arm(draw, *ls, cx - 232, hip_y + 36, color=main, skin=skin)
        _arm(draw, *rs, cx + 232, hip_y + 36, color=main, skin=skin)
    # neck + head
    draw.polygon([(cx - 34, shoulder_y + 26), (cx + 34, shoulder_y + 26),
                  (hcx + 34, head_y + head_r - 36),
                  (hcx - 34, head_y + head_r - 36)],
                   fill=_lerp(skin, (160, 110, 70), .25))
    for sgn in (-1, 1):
        draw.ellipse([hcx + sgn * head_r - 26, head_y - 6,
                      hcx + sgn * head_r + 26, head_y + 58], fill=skin)
        if cast == "guest":  # gold earrings
            ex = hcx + sgn * (head_r + 2)
            draw.ellipse([ex - 13, head_y + 52, ex + 13, head_y + 88],
                         outline=GOLD, width=7)
    draw.ellipse([hcx - head_r, head_y - head_r, hcx + head_r, head_y + head_r],
                 fill=skin, outline=(214, 168, 128), width=3)
    if cast == "villain":  # hood shadow over the top of the face
        draw.pieslice([hcx - head_r, head_y - head_r, hcx + head_r,
                       head_y + 66], 180, 360, fill=(20, 16, 34, 165))
    # hair by cast (clean-shaven faces, no beard on anyone)
    hair = st["hair_color"]
    if st["hair"] == "sweep":
        draw.pieslice([hcx - head_r - 4, head_y - head_r - 16, hcx + head_r + 4,
                       head_y + 52], 178, 362, fill=hair)
        draw.polygon([(hcx - head_r, head_y - 34), (hcx - 30, head_y - head_r + 18),
                      (hcx + 66, head_y - 66), (hcx + head_r, head_y - 40),
                      (hcx + head_r, head_y - 84), (hcx - head_r, head_y - 84)],
                     fill=hair)
    elif st["hair"] == "curly":
        rng = random.Random(7)
        for i in range(26):
            a = math.radians(180 + i * (180 / 25))
            hx = hcx + math.cos(a) * head_r * .92
            hy = head_y - 18 + math.sin(a) * head_r * .82
            r = 34 + rng.random() * 20
            draw.ellipse([hx - r, hy - r, hx + r, hy + r], fill=hair,
                         outline=(86, 72, 84), width=4)
        for i in range(9):  # top curls bounce a little
            hx = hcx - 88 + i * 22
            hy = head_y - head_r - 6 + abs(i - 4) * 7 \
                + math.sin(t * math.pi * 6 + i) * 4
            draw.ellipse([hx - 30, hy - 30, hx + 30, hy + 30], fill=hair,
                         outline=(86, 72, 84), width=4)
    elif st["hair"] == "long":
        draw.pieslice([hcx - head_r - 8, head_y - head_r - 20, hcx + head_r + 8,
                       head_y + 84], 176, 364, fill=hair)
        for sgn in (-1, 1):  # front strands over shoulders
            sway = math.sin(t * math.pi * 4 + sgn) * 7
            draw.polygon([(hcx + sgn * 84, head_y - 70),
                          (hcx + sgn * 126, head_y - 30),
                          (hcx + sgn * 138 + sway, shoulder_y + 210),
                          (hcx + sgn * 92, shoulder_y + 196)], fill=hair)
        draw.ellipse([hcx - 15, head_y - 62, hcx + 15, head_y - 32],
                     fill=(196, 40, 52))  # bindi
    # brows, glasses (host1 only), blinking eyes
    blink = (t * 5) % 1 < 0.07
    look = math.sin(t * math.pi * 2) * 7
    for sgn in (-1, 1):
        ex = hcx + sgn * 54
        if cast == "villain":  # angled angry brows
            draw.line([(ex - sgn * 36, head_y - 30), (ex + sgn * 34, head_y - 52)],
                      fill=(18, 14, 26), width=11)
        else:
            draw.arc([ex - 34, head_y - 58, ex + 34, head_y - 22],
                     195, 345, fill=hair if cast != "villain" else (18, 14, 26),
                     width=9)
        if st["glasses"]:
            draw.rounded_rectangle([ex - 46, head_y - 34, ex + 46, head_y + 38],
                                   radius=20, outline=(14, 14, 18), width=9)
        if blink:
            draw.line([(ex - 24, head_y + 2), (ex + 24, head_y + 2)],
                      fill=(20, 20, 24), width=7)
        else:
            iris = (196, 40, 52) if cast == "villain" else (20, 20, 24)
            draw.ellipse([ex + look - 13, head_y - 12, ex + look + 13, head_y + 16],
                         fill=iris)
            draw.ellipse([ex + look + 2, head_y - 9, ex + look + 10, head_y - 1],
                         fill=(255, 255, 255))
            if cast == "guest":  # eyelashes
                for k in range(3):
                    lx = ex - 22 + k * 20
                    draw.line([(lx, head_y - 16), (lx - 6 + k * 6, head_y - 30)],
                              fill=(30, 22, 20), width=6)
    if st["glasses"]:
        draw.line([(hcx - 10, head_y), (hcx + 10, head_y)],
                  fill=(14, 14, 18), width=9)
        draw.line([(hcx - head_r, head_y - 8), (hcx - 100, head_y - 8)],
                  fill=(14, 14, 18), width=8)
        draw.line([(hcx + 100, head_y - 8), (hcx + head_r, head_y - 8)],
                  fill=(14, 14, 18), width=8)
    # nose, cheeks, talking mouth (villain smirks, guest lipstick)
    draw.line([(hcx + 4, head_y + 18), (hcx - 6, head_y + 46), (hcx + 10, head_y + 50)],
              fill=(206, 154, 112), width=7)
    for sgn in (-1, 1):
        draw.ellipse([hcx + sgn * 82 - 26, head_y + 42, hcx + sgn * 82 + 26,
                      head_y + 78], fill=(248, 170, 150, 120))
    if cast == "villain" and mouth < 0.12:
        draw.arc([hcx - 46, head_y + 40, hcx + 52, head_y + 96], 15, 130,
                 fill=(120, 44, 48), width=10)   # closed smirk
    else:
        lip = (196, 64, 92) if cast == "guest" else (150, 62, 52)
        _draw_mouth_shape(draw, hcx, head_y + 66, 96, mouth, skin, lip=lip)


# ---------------------------------------------------------------- scenes
def _room(draw, t, warm=True):
    top = (58, 66, 104) if warm else (40, 52, 88)
    draw.rectangle([0, 0, W, 1420], fill=top)
    for x in range(0, W, 135):  # wall panels
        draw.line([(x, 300), (x, 1420)], fill=(255, 255, 255, 16), width=4)
    # window with sunrise + curtains
    wx, wy, ww, wh = 596, 356, 404, 520
    sky = _gradient((255, 170, 92), (255, 222, 150)).crop((0, 0, ww, wh))
    draw._image.paste(sky, (wx, wy))
    _sun(draw, wx + ww * .68, wy + wh * (.78 - .42 * t), 62, t, rays=False)
    _cloud(draw, wx + 90 + t * 130, wy + 110, .62, 220)
    draw.polygon([(wx, wy + wh), (wx + 150, wy + wh - 110),
                  (wx + 300, wy + wh - 40), (wx + ww, wy + wh - 130),
                  (wx + ww, wy + wh)], fill=(70, 130, 86))
    draw.rectangle([wx, wy, wx + ww, wy + wh], outline=(240, 235, 225), width=18)
    draw.line([(wx + ww / 2, wy), (wx + ww / 2, wy + wh)],
              fill=(240, 235, 225), width=12)
    draw.line([(wx, wy + wh / 2), (wx + ww, wy + wh / 2)],
              fill=(240, 235, 225), width=12)
    for sgn, x0 in ((-1, wx - 66), (1, wx + ww - 26)):
        pts = [(x0, wy - 34), (x0 + 92, wy - 34)]
        for k in range(7):
            pts.append((x0 + 92 - 26 + math.sin(k * 1.7 + t * 3) * 12,
                        wy + k * (wh + 60) / 6))
        pts += [(x0 + 6, wy + wh + 40)]
        draw.polygon(pts, fill=(176, 52, 72))
    draw.rectangle([wx - 84, wy - 52, wx + ww + 84, wy - 30], fill=GOLD)
    # framed poster + plant
    draw.rounded_rectangle([64, 392, 330, 650], radius=16, fill=(250, 246, 232),
                           outline=GOLD, width=8)
    _text_block(draw, "ROZ", 197, 438, 74, (200, 60, 60), 240)
    _text_block(draw, "THODA", 197, 528, 64, DARK, 240)
    px, py = 118, 1420
    draw.polygon([(px - 58, py - 130), (px + 58, py - 130), (px + 40, py),
                  (px - 40, py)], fill=(196, 96, 56))
    for i in range(7):
        a = math.radians(-160 + i * 24 + math.sin(t * 4 + i) * 4)
        ex, ey = px + math.cos(a) * 150, py - 130 + math.sin(a) * 190
        draw.line([(px, py - 130), (ex, ey)], fill=(44, 142, 74), width=11)
        draw.ellipse([ex - 34, ey - 22, ex + 34, ey + 22], fill=(56, 166, 90))
    # floor + rug
    draw.rectangle([0, 1420, W, H], fill=(122, 80, 48))
    for i in range(9):
        y = 1420 + i * 62
        draw.line([(0, y), (W, y)], fill=(96, 60, 34), width=5)
    draw.ellipse([90, 1408, 990, 1620], fill=(150, 52, 66))
    draw.ellipse([170, 1436, 910, 1592], fill=(176, 72, 86))


def _outdoor(draw, img, t, seed, dawn=True):
    top, bot = ((46, 64, 130), (255, 166, 88)) if dawn else ((38, 110, 190), (170, 226, 250))
    img.paste(_gradient(top, bot), (0, 0))
    rng = random.Random(seed)
    for _ in range(40):
        x = (rng.random() * W + t * rng.choice([-50, 70])) % W
        y = rng.random() * 760
        r = rng.choice([2, 3, 4])
        draw.ellipse([x - r, y - r, x + r, y + r], fill=(255, 244, 210, 150))
    _sun(draw, 838, 880 - t * 330, 96, t)
    _cloud(draw, 180 + t * 240, 470, 1.0)
    _cloud(draw, 760 - t * 180, 640, .8, 220)
    _cloud(draw, 420 + t * 300, 350, .66, 200)
    for i in range(5):  # birds
        bx = (140 + i * 190 + t * 260) % (W + 120) - 60
        by = 560 + (i % 3) * 64 + math.sin(t * 9 + i) * 12
        flap = math.sin(t * 22 + i * 2) * 16
        draw.arc([bx - 34, by - 18 - flap, bx, by + 18], 200, 330,
                 fill=(30, 34, 52), width=7)
        draw.arc([bx, by - 18 - flap, bx + 34, by + 18], 210, 340,
                 fill=(30, 34, 52), width=7)
    for base, amp, col, speed in ((1180, 70, (66, 128, 92), 90),
                                  (1300, 56, (44, 108, 72), 150),
                                  (1440, 40, (30, 88, 58), 230)):
        pts = [(0, H)]
        for x in range(0, W + 24, 24):
            pts.append((x, base + math.sin((x + t * speed) / 190) * amp))
        pts.append((W, H))
        draw.polygon(pts, fill=col)
    sway = math.sin(t * math.pi * 4) * 7
    _tree(draw, 96, 1470, 1.05, sway)
    _tree(draw, 992, 1490, .9, -sway)
    _tree(draw, 872, 1420, .62, sway)
    draw.polygon([(430, H), (650, H), (578, 1430), (502, 1430)],
                 fill=(232, 204, 160))  # path
    rng2 = random.Random(seed + 5)
    for _ in range(46):  # flowers / grass sparkle
        x, y = rng2.random() * W, 1460 + rng2.random() * 300
        col = rng2.choice([(255, 120, 150), (255, 220, 90), (255, 255, 255)])
        draw.ellipse([x - 7, y - 7, x + 7, y + 7], fill=col)


def _particles(draw, t, seed, n=26):
    rng = random.Random(seed)
    for _ in range(n):
        x = (rng.random() * W + math.sin(t * 6 + rng.random() * 9) * 26) % W
        y = (rng.random() * 1250 - t * 190) % 1300 + 320
        r = rng.choice([4, 6, 8])
        draw.ellipse([x - r, y - r, x + r, y + r], fill=(255, 226, 150, 130))


_PANEL_MODE = False


def _speech(draw, text, x, y, w, t, force=False):
    if _PANEL_MODE and not force:
        return  # panel mode redraws one bubble after the panel
    font = _font(43)
    lines = _wrap(draw, text, font, w - 64)[:3]
    h = 56 + len(lines) * 54
    bob = math.sin(t * math.pi * 5) * 7
    y += bob
    draw.polygon([(x + 30, y + h - 6), (x - 56, y + h + 66), (x + 118, y + h - 6)],
                 fill=(255, 255, 255))
    draw.rounded_rectangle([x, y, x + w, y + h], radius=38,
                           fill=(255, 255, 255), outline=GOLD, width=6)
    for i, line in enumerate(lines):
        tw = draw.textlength(line, font=font)
        draw.text((x + (w - tw) / 2, y + 28 + i * 54), line, font=font, fill=DARK)


def _short_line(narration: str) -> str:
    text = narration.split("—")[-1].strip()
    for sep in (". ", ", "):
        if sep in text and len(text.split(sep)[0]) >= 14:
            text = text.split(sep)[0]
            break
    return text[:64].rstrip(" ,") + ("…" if len(text) > 64 else "")


PANEL = (64, 548, 624, 1446)  # character clip inset (x0, y0, x1, y1)


def render_frame(beat: dict, topic: str, t: float, index: int,
                 total: int, seed: int, character_panel: bool = False,
                 cast: str = "fb-host1", mouth: float | None = None,
                 seconds: float = 5.0) -> Image.Image:
    """One frame; mouth 0..1 syncs the talking mouth (None = demo
    rhythm), seconds is the beat length driving body motion."""
    global _PANEL_MODE
    _PANEL_MODE = character_panel
    img = Image.new("RGB", (W, H), (30, 40, 80))
    draw = ImageDraw.Draw(img, "RGBA")
    draw._image = img  # for window sky paste in _room
    scene = beat.get("scene", "point")
    narration = beat.get("narration", "")
    low = (topic + " " + narration).lower()
    pose = _POSES[index % len(_POSES)]
    char = resolve_cast(beat, cast)  # roleplay: speaker on screen
    speaker = str(beat.get("speaker", "")).lower()

    def say(draw_, default, x, y, w):
        # roleplay beats speak their own line, not the template text
        _speech(draw_, _short_line(narration) if speaker else default,
                x, y, w, t)
    ground = 1510
    ease = min(1.0, t * 3.2)
    slide = int((1 - ease) * 420)

    # ---- background + props per beat
    if index == 0:                       # hook: bed + ringing alarm
        _room(draw, t)
        _bed(draw, 470 + slide, 1260, 560, t)
        _alarm_clock(draw, 838, 1078, 122, t)
        draw = _draw_character(draw, img, 300, ground, t, "wave", char, mouth=mouth, phase=t * seconds)
        say(draw, "Alarm baja… uthna hai!", 452, 700, 430)
    elif index == 1:                     # problem: phone snooze
        _room(draw, t, warm=False)
        _bed(draw, 430 + slide, 1300, 600, t)
        draw = _draw_character(draw, img, 292, ground, t, "think", char, mouth=mouth, phase=t * seconds)
        layer, pos = _phone(draw, 792, 880, 300, t,
                            [("5:00 AM", 74, DARK), ("Alarm!", 52, (232, 72, 72)),
                             ("SNOOZE", 56, (255, 140, 40)),
                             ("5 min aur…", 44, (90, 95, 110))], tilt=-7)
        img.paste(layer, pos, layer)
        draw = ImageDraw.Draw(img, "RGBA")
        say(draw, "Roz plan tootta hai?", 452, 470, 470)
    elif index == 2:                     # point 1: small step stairs+calendar
        _outdoor(draw, img, t, seed)
        draw = ImageDraw.Draw(img, "RGBA")
        _stairs(draw, 520 + slide, 1420, 520, t)
        _calendar(draw, 690, 500, 320, t)
        draw = _draw_character(draw, img, 300, ground, t, "point", char, mouth=mouth, phase=t * seconds)
        say(draw, "Sirf chhota kadam!", 470, 880, 430)
    elif index == 3:                     # point 2: desk, phone away
        _room(draw, t)
        _desk(draw, 500 + slide, 1240, 540, t)
        layer, pos = _phone(draw, 652, 1032, 196, t,
                            [("PHONE", 40, DARK), ("DOOR", 40, (232, 72, 72))],
                            tilt=12)
        img.paste(layer, pos, layer)
        draw = ImageDraw.Draw(img, "RGBA")
        draw.line([(560, 930), (720, 1170)], fill=(232, 72, 72), width=20)
        draw.line([(720, 930), (560, 1170)], fill=(232, 72, 72), width=20)
        draw = _draw_character(draw, img, 292, ground, t, "stop", char, mouth=mouth, phase=t * seconds)
        say(draw, "Phone door rakho!", 470, 620, 440)
    elif index == 4:                     # point 3: wall clock routine
        _room(draw, t)
        _wall_clock(draw, 790, 760, 218, t)
        _calendar(draw, 640, 1080, 300, t)
        draw = _draw_character(draw, img, 300, ground, t, "point", char, mouth=mouth, phase=t * seconds)
        say(draw, "Roz ek hi time!", 452, 470, 440)
    elif index == 5:                     # example: sunrise walk
        _outdoor(draw, img, t, seed)
        draw = ImageDraw.Draw(img, "RGBA")
        cx = 300 + t * 330
        draw = _draw_character(draw, img, cx, ground, t, "walk", char, mouth=mouth, phase=t * seconds)
        say(draw, "7 din me farak dikhega!", 528, 640, 500)
    elif index == 6:                     # lesson: trophy
        _outdoor(draw, img, t, seed, dawn=False)
        draw = ImageDraw.Draw(img, "RGBA")
        if "otp" in low or "thag" in low or "paisa" in low:
            _shield(draw, 800, 920, 230, t)
        else:
            _trophy(draw, 800, 1080, 250, t)
        draw = _draw_character(draw, img, 300, ground, t, "thumbs", char, mouth=mouth, phase=t * seconds)
        _speech(draw, _short_line(narration), 462, 500, 520, t)
    else:                                # end: follow
        img.paste(_gradient((18, 20, 34), (74, 54, 18)), (0, 0))
        draw = ImageDraw.Draw(img, "RGBA")
        _particles(draw, t, seed, 44)
        draw = _draw_character(draw, img, 540, 1480, t, "both_up", char, mouth=mouth, phase=t * seconds)
        draw.rounded_rectangle([140, 330, 940, 560], radius=44,
                               fill=(0, 0, 0, 175), outline=GOLD, width=7)
        _text_block(draw, "FOLLOW KARO", 540, 378, 88, GOLD, 780, max_lines=1)
        _text_block(draw, "Like  •  Comment  •  Share", 540, 486, 46,
                    (255, 255, 255), 760)
        for i in range(7):
            hx = 150 + i * 130
            hy = 660 + math.sin(t * 8 + i * 1.4) * 22
            draw.polygon([(hx, hy + 44), (hx - 40, hy - 6), (hx - 16, hy - 38),
                          (hx, hy - 14), (hx + 16, hy - 38), (hx + 40, hy - 6)],
                         fill=(244, 84, 110))
    _particles(draw, t, seed + index)
    if character_panel:
        x0, y0, x1, y1 = PANEL
        draw.rounded_rectangle([x0 - 10, y0 - 10, x1 + 10, y1 + 10],
                               radius=44, fill=GOLD)
        draw.rounded_rectangle([x0, y0, x1, y1], radius=36, fill=(24, 28, 44))
        if index < total - 1:
            _speech(draw, _short_line(narration), 664, 600, 380, t, force=True)

    if speaker:  # roleplay name chip: who is speaking
        label = {"host": "HOST", "guest": "GUEST",
                 "villain": "THAG (VILLAIN)",
                 "narrator": "HOST"}.get(speaker, speaker.upper())
        chip_col = {"guest": (168, 36, 84), "villain": (120, 28, 40)}.get(
            speaker, (16, 18, 28))
        font = _font(40)
        tw = draw.textlength(label, font=font)
        draw.rounded_rectangle([36, 344, 36 + tw + 56, 344 + 74], radius=37,
                               fill=chip_col + (235,), outline=GOLD, width=4)
        draw.text((64, 358), label, font=font, fill=(255, 255, 255))

    # ---- top title band + big overlay
    draw.rectangle([0, 0, W, 148], fill=(8, 10, 18, 205))
    draw.rectangle([0, 148, W, 156], fill=GOLD)
    _text_block(draw, topic, W / 2, 30, 58, (255, 255, 255), 980, max_lines=1)
    draw.ellipse([34, 44, 94, 104], fill=GOLD)
    _text_block(draw, str(index + 1), 64, 52, 44, DARK, 60, max_lines=1)
    overlay = beat.get("overlay", "")
    if index < total - 1:
        font = _font(84)
        tw = min(draw.textlength(overlay, font=font), 900)
        pop = 1 + math.sin(min(t * 3, 1) * math.pi) * .05
        bw, bh = tw * pop + 110, 138
        draw.rounded_rectangle([(W - bw) / 2, 182, (W + bw) / 2, 182 + bh],
                               radius=42, fill=(10, 12, 22, 218),
                               outline=GOLD, width=6)
        _text_block(draw, overlay, W / 2, 206, 84, GOLD, 920, max_lines=1)

    # ---- bottom narration panel + progress dots
    panel_y = 1568
    draw.rounded_rectangle([36, panel_y, W - 36, 1812], radius=40,
                           fill=(8, 10, 18, 222), outline=(255, 255, 255, 70),
                           width=3)
    _text_block(draw, narration, W / 2, panel_y + 34, 47,
                (255, 255, 255), 920, max_lines=4)
    for i in range(total):
        cx = W / 2 + (i - (total - 1) / 2) * 64
        active = i == index
        r = 17 if active else 11
        draw.ellipse([cx - r, 1864 - r, cx + r, 1864 + r],
                     fill=GOLD if active else (255, 255, 255, 110))
    frac = (index + t) / max(total, 1)
    draw.rectangle([0, H - 16, W, H], fill=(255, 255, 255, 70))
    draw.rectangle([0, H - 16, W * frac, H], fill=GOLD)
    return img


def render_beat_clip(beat: dict, topic: str, index: int, total: int,
                     seconds: float, dest: Path,
                     character_panel: bool = False,
                     cast: str = "fb-host1",
                     mouth_levels: list[float] | None = None) -> Path:
    """Render one moving beat clip (1080x1920, silent) via ffmpeg pipe.

    mouth_levels is per-frame mouth openness from the voice track
    amplitude; None uses the rhythmic demo pattern.
    """
    frames = max(int(seconds * FPS), 1)
    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-preset", "veryfast", "-crf", "20", "-r", "30", str(dest)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for f in range(frames):
            level = None
            if mouth_levels:
                level = mouth_levels[min(
                    int(f / frames * len(mouth_levels)),
                    len(mouth_levels) - 1)]
            img = render_frame(beat, topic, f / frames, index, total,
                               seed=index * 97 + 13,
                               character_panel=character_panel, cast=cast,
                               mouth=level, seconds=seconds)
            proc.stdin.write(img.tobytes())
    finally:
        proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg failed rendering beat {index}")
    return dest


def make_poster(topic: str, beat: dict, dest: Path,
                cast: str = "fb-host1") -> Path:
    img = render_frame(beat, topic, 0.55, 0, 8, seed=7, cast=cast)
    img = img.crop((0, 240, W, 240 + 1350)).resize((1080, 1350))
    draw = ImageDraw.Draw(img, "RGBA")
    draw.rounded_rectangle([60, 40, 1020, 300], radius=40,
                           fill=(8, 10, 18, 215), outline=GOLD, width=6)
    _text_block(draw, topic, 540, 84, 84, GOLD, 880, max_lines=2)
    img.save(dest, quality=90)
    return dest
