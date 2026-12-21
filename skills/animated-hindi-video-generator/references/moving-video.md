# Moving video workflow

Animated moving video is the primary mode for **every topic** — story,
study, festival, motivation, news, history, science, comedy, and
cyber-safety alike. Two visual modes, same script/voice/caption pipeline:

1. **Moving (primary)** — generated flat 2D cartoonish scene clips.
2. **Images-heavy slides** — rich scene images per beat (fallback).

Never promise moving clips before testing the generator once for that
build. If generation is unavailable, blocked, or returns unusable clips,
fall back to images/slides and say so plainly in the delivery note —
don't retry in a loop and don't stall the video.

## Clip plan

- **6 clips × ~10s** covers a 55–65s narration: hook, story/explanation
  x2, turn, takeaways, close. Or **beat clips**: one short clip per
  script beat when beats are uneven.
- Text-heavy boards (rules, dates, formulas, law) often render text
  badly in video generation. A hybrid is fine: moving story clips +
  clean still boards for those beats.
- Keep characters consistent: use the locked host blocks and any
  story-character blocks in `character-sheet.md` (animated, flat 2D
  cartoonish; Host 1 black coat + glasses, Host 2 curly hair neon
  studio), copied word for word into every prompt. Text-only prompts —
  a photo reference pushes photorealism and can pull in a real face,
  which is against the format rules.
- Vertical 1080×1920. Minimal overlay text added at assembly, not baked
  into generation where it garbles.

## Image-to-video prompts

Generate the scene image first, check it, then animate it:

```
Flat 2D cartoon, vertical 9:16. <host description, identical every time>.
<one clear action>. <setting>. Camera: slow push-in. No text, no logos,
no real faces, no watermark.
```

- One action per clip; complex multi-step action garbles.
- Check every clip's frames: host consistent, no extra limbs/faces,
  no invented readable text or amounts on phone screens. A phone screen
  showing a wrong amount is a rebuild, not a shrug.
- Reject and regenerate once; if it fails again, use the still image for
  that beat (hybrid) rather than burning the build.

## Assembly

```bash
python3 scripts/assemble_clips.py --clips clips/ --audio voice.mp3 --output video.mp4
```

- Clips are normalised to 1080×1920 (scale + pad, never stretch),
  30fps, H.264 yuv420p TV range, concatenated in filename order, and
  trimmed/padded to the narration length.
- Name clips in beat order: `01-hook.mp4`, `02-story.mp4`, ...
- Then verify: `python3 scripts/check_video.py video.mp4` and a visual
  frame check (host, text, images/clips dominate).

## Fallback rule

Generator down/blocked → same script, scene images per beat,
`assemble_slides.py`. The audience cares about the story and the
takeaway; a clean images-heavy video today beats a moving video
next week.
