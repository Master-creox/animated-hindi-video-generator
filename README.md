# animated-hindi-video-generator

An agent skill that turns **any topic** into a ready-to-post animated
short video: fact-checked script, flat 2D cartoonish moving clips,
voiceover, vertical 1080×1920 assembly, caption, and pin comment.

Every field has its own knowledge guide: cyber-security, Indian laws
(optional module), programming, AI/ML, study/education, science,
history, festival/culture, motivation/life, news explainer,
business/money basics, health/fitness (general), sports, and
comedy/story — each with topic ideas, fact-check approach, script
angles, visual scene ideas, and common mistakes. Hindi/Hinglish by
default, English when asked.

Built from a real, running workflow — 160+ Hindi animated videos
published for an Indian audience — and packaged so any coding agent can
repeat it for any subject.

## Why

A short animated story reaches people that text never does. The same
loop that explains a scam in 60 seconds can teach a science concept,
retell a history moment, celebrate a festival, or motivate a student —
as long as the hook lands in 3 seconds, every beat is a scene, and the
ending gives the viewer one clear takeaway. This skill makes producing
those videos a repeatable loop instead of a one-off effort.

## Topic categories

| Category | Example | Structure |
|----------|---------|-----------|
| Story | A small-town boy's first train journey | Hook → story beats → twist → lesson |
| Study / education | Photosynthesis in 60 seconds | Question → explanation → example → recap |
| Festival | Why we light diyas on Diwali | Scene → origin story → meaning → wishes |
| Motivation | Exam me fail, phir topper | Low point → struggle → turn → 3 habits |
| News explainer | New rule explained simply | Headline → what changed → who is affected → what to do |
| History | 16 December 1971 | Date hook → events → outcome → why it matters |
| Science | Why is the sky blue? | Wonder hook → mechanism → everyday example |
| Comedy | Hostel life problems | Setup → escalation → punchline |
| Cyber-safety | Fake hotel booking scam | Loss hook → trick → law → 3 rules → 1930 |

Per-category structures live in
`skills/animated-hindi-video-generator/references/topic-types.md`; per-field
knowledge guides live in
`skills/animated-hindi-video-generator/references/fields/` (index: `fields/README.md`).

## What it does

| Stage | Input | Output |
|-------|-------|--------|
| Topic | Any theme + category | Duplicate check against past topics |
| Fact check | Topic | Verified facts; law/penalty/reporting only for legal or scam topics |
| Script | Verified facts | 45–65s narration (Hindi Roman/Hinglish or English), ~180–220 words |
| Scenes | Script beats | Animated flat 2D cartoonish **moving clips** (6×~10s, locked host + story characters) as the primary mode; rich scene images as fallback, minimal short text overlay |
| Voice | Script | Voiceover audio in the chosen language |
| Assemble | Clips/images + audio | Vertical 1080×1920 MP4, scenes dominate |
| Poster + caption + pin + first comment | Topic, hook, takeaway | 1080x1350 poster, short caption, 3-point pin (1930 only for scam), first comment with a viewer question |
| Verify | Finished MP4 | ffprobe check: duration, resolution, codec |

## Install

Copy the skill into your agent's skills directory:

```bash
git clone https://github.com/Master-creox/animated-hindi-video-generator.git
cp -R animated-hindi-video-generator/skills/animated-hindi-video-generator <your-agent-skills-dir>/
```

Requirements: Python 3.10+ (standard library only for the scripts),
`ffmpeg` and `ffprobe` on PATH. Image, clip and voice generation use
whatever tools your agent already has — the skill defines the workflow,
not a vendor.

## Usage

Ask your agent:

> "Make a Hindi animated video about why the sky is blue."
> "Make a motivation video for students before exams."
> "Make a Hindi safety video about fake hotel booking scams."

The agent follows `skills/animated-hindi-video-generator/SKILL.md` end to end.

The helper scripts also work standalone:

```bash
# Caption + pin — general topic (no reporting line)
python3 skills/animated-hindi-video-generator/scripts/make_caption.py \
  --category general \
  --topic "Subah 4 Baje Uthna" \
  --hook "Topper ka secret alarm nahi, routine hai." \
  --lesson "Roz ek hi time par uthne se dimaag khud fresh rehta hai." \
  --action "Kal se sirf 30 minute pehle utho, phone door rakho." \
  --rule "Sone ka time fix karo" \
  --rule "Phone bed se door rakho" \
  --rule "Uthte hi paani aur roshni" \
  --hashtag Motivation --hashtag StudentLife

# Caption + pin — scam topic (adds the 1930 reporting line)
python3 skills/animated-hindi-video-generator/scripts/make_caption.py \
  --category scam \
  --topic "Fake Hotel Booking" \
  --hook "New Year hotel aadhe daam me mila, advance gaya, hotel hai hi nahi." \
  --rule "Official app/website se book karo, ad wale link se nahi" \
  --rule "Advance personal UPI par kabhi mat bhejo" \
  --rule "Hadd se sasta daam + jaldi ka pressure = khatra" \
  --hashtag FakeHotelBooking --hashtag CyberSafety

# Assemble moving clips + voiceover into a vertical MP4 (primary mode)
python3 skills/animated-hindi-video-generator/scripts/assemble_clips.py \
  --clips clips/ --audio voice.mp3 --output video.mp4

# Or assemble scene images + voiceover (fallback mode)
python3 skills/animated-hindi-video-generator/scripts/assemble_slides.py \
  --images scenes/ --audio voice.mp3 --output video.mp4

# Verify the result
python3 skills/animated-hindi-video-generator/scripts/check_video.py video.mp4
```

## Standalone generator (no agent, your keys, your limits)

The `generator/` package runs the whole pipeline by itself — no AI
agent and no agent quota involved:

```bash
pip install -r requirements.txt          # Pillow; ffmpeg/ffprobe on PATH

# Offline demo — no keys at all: template script, locally rendered
# animated scenes (every beat moving), generated music bed
python3 -m generator --topic "Subah jaldi uthna" \
  --field motivation --mode moving --demo

# FB-style AI scenes — free, no key (Pollinations, slow: 1 image/45s)
python3 -m generator --topic "Subah jaldi uthna" --field motivation \
  --ai-images pollinations --voice edge

# Your providers — copy .env.example to .env and add YOUR keys:
#   AGNES_API_KEY        free-trial AI moving clips (best free route)
#   HF_TOKEN             Hugging Face FLUX scene images (cheap, not free)
#   FAL_KEY / REPLICATE_API_TOKEN   paid AI moving clips
#   MASTER_CREOX_API_URL / MASTER_CREOX_API_KEY  script brain
python3 -m generator --topic "Subah jaldi uthna" --field motivation
```

Provider setup step-by-step (Hinglish) with honest costs:
`docs/provider-setup.md`.

Output (`outputs/video/`): `video.mp4` (1080×1920), `poster.jpg`,
`caption.txt`, `pin.txt`, `script.md`, `result.json`. Provider HTTP
contracts and fallback order: `docs/providers.md`. Keys are read from
the environment only and never committed (`.env` is git-ignored).

The offline renderer draws rich FB-style flat-2D cartoon scenes with
detailed props (bed, ringing alarm, phone, desk, calendar, stairs,
wall clock, trophy), speech bubbles, big overlay text and progress
dots — every beat moving, native 1080x1920.

Character selection with `--cast`:

```bash
python3 -m generator --topic "Subah jaldi uthna" --field motivation --demo
# default cast fb-host1: bundled cartoon host (black coat + glasses)
python3 -m generator --topic "Subah jaldi uthna" --field motivation \
  --demo --cast fb-host2   # bundled curly-hair neon-hoodie host
python3 -m generator --topic "Subah jaldi uthna" --field motivation \
  --demo --cast host2      # drawn vector casts: host1 host2 guest villain
```

`fb-host1` / `fb-host2` use our own bundled FB-style character asset
pack (`assets/characters/`, transparent PNG poses — no key, no
stock). Drawn casts: host1 (black coat + glasses), host2 (curly +
neon hoodie, no glasses), guest (female, kurta + dupatta), villain
(dark hood). In roleplay mode the speaking character appears on
screen with a name chip.

Every character talks and moves with the whole body: the mouth opens
and closes while speaking — synced to the voice track's amplitude
when a voice is present (edge-tts / Piper / TTS provider), rhythmic
syllable pattern in demo mode — and the body bounces, sways, tilts
its head, squash-and-stretches, walks in at each beat and switches
arm poses (wave / point / thumbs) while talking.

Free 2D character clips from Pixabay can be composited in at runtime
with your own free API key, or from clips you download into
`assets/local/` — stock files are never bundled in this repo (Pixabay
license forbids standalone redistribution). See
`docs/pixabay-characters.md`.

Roleplay mode gives each character a distinct free voice (host /
guest / villain) via edge-tts Hindi voices (no key) or offline Piper,
and shows the speaking character on screen:
`python -m generator --topic "Fake Bank Call" --roleplay --cast fb-host2`.
See `docs/free-voices-roleplay.md`.

Honest limit: the offline demo is drawn flat-2D animation with a
template script, not AI cartoon footage; without a voice engine it
uses a generated music bed (no voiceover), clearly labelled. Full AI
cartoon quality needs your own video/image provider key — then the
limits are yours, not any agent's.

## Examples

- `examples/sample-script.md` + `examples/sample-caption.md` — cyber-safety
  worked example (fake hotel booking scam).
- `examples/sample-motivation.md` — non-cyber worked example
  (student motivation: subah jaldi uthna), script + caption + pin.

## Optional law module

`references/laws-india.md` (IT Act, BNS, DPDP, POCSO, Copyright,
IT/E-Commerce Rules, NCSP) is an **optional module** — used only when
the topic is legal, scam, or safety related. Other categories never
force a law beat or a reporting line into the video.

## Honest limits

- The skill is a workflow, not a video model. Clip/image/voice quality
  depends on the tools your agent has access to.
- Facts, dates and law figures must be re-verified for every video;
  field guides tell the agent how to research, they are not a live
  fact/legal/medical/financial database. Health content is general
  wellness only; money content is general education only.
- Narration must be listened to by a human before upload. The verify
  step checks the file, not the pronunciation.
- One video at a time, reviewed by a person, beats bulk auto-posting.
  This skill deliberately has no auto-upload.

## Safety rules baked in

- No real person's face by default; cartoon/illustrated characters only.
- No invented statistics, amounts, dates, or case outcomes.
- Scam/safety videos end with the reporting route: **1930** and
  **cybercrime.gov.in** (India). Other topics do not carry it.
- Awareness and protection only — never instructions to commit fraud.

## License

MIT — see `LICENSE`.
