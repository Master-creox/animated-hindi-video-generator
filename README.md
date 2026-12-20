# hindi-cyber-safety-video-skill

An agent skill that turns one cyber-scam topic into a ready-to-post Hindi
cyber-safety short video: fact-checked script, scene images, voiceover,
vertical 1080×1920 assembly, caption, and pin comment.

Built from a real, running workflow — 160+ Hindi safety-tip videos published
for an Indian audience — and packaged so any coding agent can repeat it.

## Why

Most people in India lose money to scams that follow a simple pattern:
a fake link, a fake official, a small advance payment, then silence.
Short Hindi videos that show the story, name the law, and give three clear
rules reach people that English advisories never do. This skill makes
producing those videos a repeatable loop instead of a one-off effort.

## What it does

| Stage | Input | Output |
|-------|-------|--------|
| Topic | One scam theme | Duplicate check against past topics |
| Fact check | Topic | Verified law, penalty, and reporting route |
| Script | Verified facts | 45–65s Hindi (Roman/Hinglish) narration, ~180–220 words |
| Scenes | Script beats | Animated flat 2D cartoonish moving clips (6×~10s, locked host character) when a generator is available; rich scene images as fallback, minimal short text overlay |
| Voice | Script | Hindi voiceover audio |
| Assemble | Images + audio | Vertical 1080×1920 MP4, images-heavy |
| Caption + pin | Topic, hook, law | Short caption and 3-rule pin comment |
| Verify | Finished MP4 | ffprobe check: duration, resolution, codec |

## Install

Copy the skill into your agent's skills directory:

```bash
git clone https://github.com/Master-creox/hindi-cyber-safety-video-skill.git
cp -R hindi-cyber-safety-video-skill/skills/hindi-cyber-safety-video <your-agent-skills-dir>/
```

Requirements: Python 3.10+ (standard library only for the scripts),
`ffmpeg` and `ffprobe` on PATH. Image and voice generation use whatever
tools your agent already has — the skill defines the workflow, not a vendor.

## Usage

Ask your agent:

> "Make a Hindi safety video about fake hotel booking scams."

The agent follows `skills/hindi-cyber-safety-video/SKILL.md` end to end.

The helper scripts also work standalone:

```bash
# Caption + pin comment
python3 skills/hindi-cyber-safety-video/scripts/make_caption.py \
  --topic "Fake Hotel Booking" \
  --hook "New Year hotel aadhe daam me mila, advance gaya, hotel hai hi nahi." \
  --rule "Official app/website se book karo, ad wale link se nahi" \
  --rule "Advance personal UPI par kabhi mat bhejo" \
  --rule "Hadd se sasta daam + jaldi ka pressure = khatra" \
  --hashtag FakeHotelBooking --hashtag CyberSafety

# Assemble moving clips + voiceover into a vertical MP4
python3 skills/hindi-cyber-safety-video/scripts/assemble_clips.py \
  --clips clips/ --audio voice.mp3 --output video.mp4

# Or assemble scene images + voiceover (fallback mode)
python3 skills/hindi-cyber-safety-video/scripts/assemble_slides.py \
  --images scenes/ --audio voice.mp3 --output video.mp4

# Verify the result
python3 skills/hindi-cyber-safety-video/scripts/check_video.py video.mp4
```

## Example

See `examples/sample-script.md` and `examples/sample-caption.md` for a
complete worked example (fake hotel booking scam).

## Honest limits

- The skill is a workflow, not a video model. Image/voice quality depends
  on the tools your agent has access to.
- Law and penalty figures must be re-verified for every video; this repo
  does not ship a legal database.
- Narration must be listened to by a human before upload. The verify step
  checks the file, not the pronunciation.
- One video at a time, reviewed by a person, beats bulk auto-posting.
  This skill deliberately has no auto-upload.

## Safety rules baked in

- No real person's face by default; cartoon/illustrated host only.
- No invented statistics, amounts, or case outcomes.
- Every scam video ends with the reporting route: **1930** and
  **cybercrime.gov.in** (India).
- Awareness and protection only — never instructions to commit fraud.

## License

MIT — see `LICENSE`.
