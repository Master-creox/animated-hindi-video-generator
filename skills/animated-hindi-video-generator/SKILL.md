---
name: animated-hindi-video-generator
description: Make an animated flat 2D cartoonish short video on ANY field — cyber-security, Indian laws, programming, AI/ML, study/education, science, history, festival/culture, motivation/life, news explainer, business/money basics, health/fitness (general), sports, comedy/story — with field guide, research/fact check, 45-65s script (Hindi Roman/Hinglish or English), moving clips (scene images as fallback), voiceover, poster, vertical 1080x1920 assembly, short caption, 3-point pin and first comment, with ffprobe verification. Use when the user asks for an animated/cartoon short video, reel, explainer, story, motivational, educational, or scam-awareness video in Hindi, Hinglish, or English.
version: 3.0.0
---

# animated-hindi-video-generator

Any topic in, one ready-to-post animated video out. The loop:

```
topic -> field selection (references/fields/) -> duplicate check
  -> research/fact check (field guide sources) -> script
  -> moving clips (images fallback) -> voice -> assemble
  -> poster + caption + pin + first comment -> verify -> hand over
```

Deliver **one video at a time**. The human uploads it; never auto-post.

## 1. Topic, field selection and duplicate check

- Take the theme the user gives and pick its **field** from
  `references/fields/README.md` — cyber-security, programming, ai-ml,
  study-education, science, history, festival-culture, motivation-life,
  news-explainer, business-money, health-fitness, sports,
  comedy-story — and open that field guide. Indian laws
  (`references/laws-india.md`) are the optional module paired with
  legal/scam topics. Mixed topics: primary field decides structure,
  secondary field contributes its fact-check rules.
- Pick the script category from `references/topic-types.md`; the field
  guide adds topic ideas, sources, angles, visuals, and mistakes to
  avoid for that field.
- Language: Hindi narration in Roman script (Hinglish) by default;
  full English when the user asks or the audience is English.
- If they share a reel/post, use the theme only — build an original
  video, never copy its video, music, or text.
- Check the topic against videos already made. A repeat is only allowed
  with a genuinely new angle, and say so plainly.
- Prefer timely topics (festivals, exam season, a current news hook)
  when the user has no specific theme.

## 2. Research / fact check — before scripting

Follow the field guide's fact-check approach (primary/official sources
first). Verify, from a reliable source, every claim the script will make:
dates, names, numbers, how a process works, what a rule actually says.
No invented statistics, amounts, dates, or outcomes — illustrative
story details must read as a story, not a news claim. If a shared
reel's claim is wrong (wrong year, wrong amount), correct it in the
video and tell the user what changed.

**Law module (optional):** only for legal, scam, or safety topics,
open `references/laws-india.md` for the verified Indian law figures
(IT Act, BNS, DPDP, POCSO, Copyright, IT/E-Commerce Rules, NCSP),
re-verify against the bare Act, and note its traps: IT 66A is struck
down (2015), 69B/72A figures changed under Jan Vishwas 2023, DPDP
routes to the Board not 1930, NCSP 2013 is policy not law. Scam topics
carry the reporting route **1930** / **cybercrime.gov.in**. All other
categories skip the law beat and the reporting line entirely.

## 3. Script — 45–65 seconds

- ~180–220 words ≈ 55–65s at a natural pace, in the chosen language.
- Structure per category in `references/topic-types.md`; the common
  spine (detail in `references/script-format.md`):
  1. Hook: a question, loss, wonder, or punchline setup — first 3 seconds.
  2. Story/explanation: beat by beat, one scene per sentence.
  3. Turn: the twist, mechanism, or realisation, in plain words.
  4. Three takeaways (`1. 2. 3.`) the viewer can act on or remember.
  5. Close: one spoken follow/ending line.
  (Scam topics insert the law beat and reporting line before the close.)
- Explain technical/legal terms in plain words the first time they appear.
- Write for the ear: short sentences, no tongue-twisters, numbers spoken
  the way people say them.

## 4. Scenes — moving animated clips primary, images fallback

Detail in `references/moving-video.md`. The look is locked in
`references/character-sheet.md`: animated, flat 2D cartoonish, two
alternating hosts (black coat + glasses / curly hair, neon studio),
plus story-specific characters defined the same way. Character blocks
are copied word for word into every prompt.

- **Moving mode (primary):** 6 clips × ~10s (hook, story x2, turn,
  takeaways, close) or one clip per beat. Image first, check it, then
  animate with an image-to-video prompt: identical text-only character
  description every time, one clear action, no text/logos/real faces.
  Text-heavy boards (rules, dates, formulas) may stay clean stills
  (hybrid) — generated board text garbles.
- Test the clip generator once per build; never promise moving clips
  before that test.
- **Fallback:** generator unavailable/blocked or a clip fails twice →
  rich scene images on almost every beat, same script. Say plainly in
  the delivery note that it is the images version and why.
- Simple text-board slides do not hold attention; the picture carries
  the story.
- **Never a real person's face by default** — only if the user
  explicitly asks and confirms which photo.
- Text overlay: a few words per beat, large and readable on a phone.
  The narration says the detail; the screen shows the scene.
- Vertical 1080×1920 composition. Check frames before delivery: scenes
  dominate, text is complete and uncut, characters are consistent.

## 5. Voice

- One consistent voice per series/language; note the exact voice ID in
  the project so it never silently changes.
- Generate per-beat or per-paragraph so timing can be adjusted.
- **Narration is not verified until a human listens.** State that on
  every delivery: "listen before upload."

## 6. Assemble

```bash
# Moving clips (primary):
python3 scripts/assemble_clips.py --clips clips/ --audio voice.mp3 --output video.mp4
# Images fallback:
python3 scripts/assemble_slides.py --images scenes/ --audio voice.mp3 --output video.mp4
```

- Clips/images are scaled/padded to 1080×1920, never stretched.
- Output is H.264, yuv420p, TV (limited) range — the script applies the
  range conversion so players don't wash out or mis-flag the file.
- Duration target 45–65s. If narration runs long, tighten the script;
  don't just speed the voice up.

## 7. Poster, caption, pin and first comment

- **Poster:** one 1080x1350 image in the video's cartoon style — big
  readable title (audience script), host/story character, one scene
  element from the hook. No real face unless user confirmed, no fake
  claims or amounts on the poster. Check spelling visually.
- **First comment:** one ready-to-paste comment that starts discussion
  (a genuine question to viewers) — no engagement bait, no begging.

```bash
# General topic:
python3 scripts/make_caption.py --category general --topic "..." \
  --hook "..." --rule "..." --rule "..." --rule "..." --hashtag Topic
# Scam topic (adds 1930 reporting line):
python3 scripts/make_caption.py --category scam --topic "..." \
  --hook "..." --rule "..." --rule "..." --rule "..." --hashtag CyberSafety
```

Rules in `references/caption-pin.md`: short caption (hook + one lesson
+ one action + 2–3 hashtags; reporting route only for scam topics),
pin comment with the numbered 3 takeaways, first comment with one
genuine viewer question.

## 8. Verify and hand over

```bash
python3 scripts/check_video.py video.mp4
```

Confirm duration, 1080×1920, codec. Walk
`references/quality-checklist.md`. Hand over in this order: video,
poster, caption, pin comment, first comment — plus the
listen-before-upload warning. One video per delivery unless the user
asks for a bundle.

## Safety rules (non-negotiable)

- No real face, no real victim's identity, no personal data on screen.
- Scam/safety topics: awareness and protection only, never explain how
  to run the scam in usable detail; supportive framing for victims
  (especially women/children topics) — blame the criminal, never the
  victim; no child characters in exploitation topics, explain to
  parents instead.
- News/history/science: no invented facts, no presenting opinion or
  rumour as confirmed news; date every claim that can go stale.
- No engagement bait, no fake promises (free money, guaranteed
  followers, guaranteed results).
- Field limits: health = general wellness only, no medical advice;
  money = general education, no investment tips or return promises;
  sports = no betting promotion; programming code must be run/tested
  before it is shown. This skill is a workflow with field guides, not
  a live knowledge database — research every video fresh.
