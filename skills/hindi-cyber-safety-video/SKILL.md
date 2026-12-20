---
name: hindi-cyber-safety-video
description: Make a Hindi cyber-safety short video from one scam topic — fact/law check, 45-65s Hindi (Roman/Hinglish) script, scene images, voiceover, vertical 1080x1920 images-heavy assembly, short caption and 3-rule pin comment, with ffprobe verification. Use when the user asks for a scam-awareness, cyber-safety, fraud-alert or safety-tip video for an Indian audience, in Hindi or Hinglish.
version: 1.0.0
---

# hindi-cyber-safety-video

One topic in, one ready-to-post video out. The loop:

```
topic -> duplicate check -> fact/law check -> script -> scene images
      -> voice -> assemble -> caption + pin -> verify -> hand over
```

Deliver **one video at a time**. The human uploads it; never auto-post.

## 1. Topic and duplicate check

- Take the scam theme the user gives. If they share a reel/post, use the
  theme only — build an original video, never copy its video, music, or text.
- Check the topic against videos already made. A repeat is only allowed
  with a genuinely new angle, and say so plainly.
- Prefer timely topics (festival offers, exam season, tax season) when the
  user has no specific theme.

## 2. Fact and law check — before scripting

Verify, from a reliable source, every claim the script will make.
`references/laws-india.md` carries the verified figures for the relevant
Indian laws (IT Act, BNS, DPDP, POCSO, Copyright, IT/E-Commerce Rules,
NCSP) — start there, re-verify against the bare Act, and note its traps:
IT 66A is struck down (2015), 69B/72A figures changed under Jan Vishwas
2023, DPDP routes to the Board not 1930, NCSP 2013 is policy not law.

- The exact law section and penalty (e.g. BNS 318(4) cheating, IT Act 66D
  cheating by personation). Never quote a penalty from memory alone.
- Dates and scheme rules (amounts, eligibility, official websites).
- The reporting route: **1930** and **cybercrime.gov.in** for India.

If a shared reel's claim is wrong (wrong year, wrong amount), correct it in
the video and tell the user what changed. No invented statistics, amounts,
or case outcomes — illustrative story amounts must read as a story, not a
news claim.

## 3. Script — 45–65 seconds

- Hindi narration written in Roman script (Hinglish) so any TTS voice and
  any reader can handle it. ~180–220 words ≈ 55–65s at a natural pace.
- Structure (detail in `references/script-format.md`):
  1. Hook: the loss, in the first 3 seconds.
  2. Story: how the scam unfolded, beat by beat.
  3. Twist: the law, explained in one simple line.
  4. Three rules (`1. 2. 3.`) the viewer can act on.
  5. Reporting line: 1930 / cybercrime.gov.in.
  6. Close: a follow line, spoken once.
- Explain legal/technical terms in plain words the first time they appear.
- Write for the ear: short sentences, no tongue-twisters, numbers spoken
  the way people say them.

## 4. Scenes — moving clips when available, images-heavy otherwise

Detail in `references/moving-video.md`. Test the clip generator once per
build; never promise moving clips before that test. The look is locked
in `references/character-sheet.md`: animated, flat 2D cartoonish, two
alternating hosts (black coat + glasses / curly hair, neon studio),
host block copied word for word into every prompt.

- **Moving mode:** 6 clips × ~10s (hook, story x2, turn/law, rules,
  close) or one clip per beat. Image first, check it, then animate with
  an image-to-video prompt: identical text-only host description every
  time, one clear action, no text/logos/real faces. Rules/law boards may
  stay clean stills (hybrid) — generated board text garbles.
- **Fallback:** generator unavailable/blocked or a clip fails twice →
  rich scene images on almost every beat, same script. Say plainly in
  the delivery note that it is the images version and why.
- Simple text-board slides do not hold attention; the picture carries
  the story.
- One consistent illustrated/cartoon host character across videos.
  **Never a real person's face by default** — only if the user explicitly
  asks and confirms which photo.
- Text overlay: a few words per beat, large and readable on a phone.
  The narration says the detail; the screen shows the scene.
- Vertical 1080×1920 composition. Check frames before delivery: images
  dominate, text is complete and uncut, host look is consistent.

## 5. Voice

- One consistent Hindi voice across the series; note the exact voice ID in
  the project so it never silently changes.
- Generate per-beat or per-paragraph so timing can be adjusted.
- **Narration is not verified until a human listens.** State that on every
  delivery: "listen before upload."

## 6. Assemble

```bash
# Moving clips:
python3 scripts/assemble_clips.py --clips clips/ --audio voice.mp3 --output video.mp4
# Images fallback:
python3 scripts/assemble_slides.py --images scenes/ --audio voice.mp3 --output video.mp4
```

- Images are scaled/padded to 1080×1920, never stretched.
- Output is H.264, yuv420p, TV (limited) range — the script applies the
  range conversion so players don't wash out or mis-flag the file.
- Duration target 45–65s. If narration runs long, tighten the script;
  don't just speed the voice up.

## 7. Caption and pin

```bash
python3 scripts/make_caption.py --topic "..." --hook "..." \
  --rule "..." --rule "..." --rule "..." --hashtag CyberSafety
```

Rules in `references/caption-pin.md`: short caption (hook + one lesson +
reporting route + 2–3 hashtags), pin comment with the numbered 3 rules and
1930 / cybercrime.gov.in.

## 8. Verify and hand over

```bash
python3 scripts/check_video.py video.mp4
```

Confirm duration, 1080×1920, codec. Walk `references/quality-checklist.md`.
Hand over in this order: video, caption, pin comment — plus the
listen-before-upload warning. One video per delivery unless the user asks
for a bundle.

## Safety rules (non-negotiable)

- Awareness and protection only. Never explain how to run the scam in
  usable detail.
- No real face, no real victim's identity, no personal data on screen.
- Supportive framing for victims (especially women/children topics):
  blame the criminal, never the victim; no child characters in
  exploitation topics — explain to parents instead.
- No engagement bait, no fake promises (free money, guaranteed followers).
