# Free voice-overs + character roleplay

Har character ko alag voice: host, guest aur villain alag-alag awaaz me
bolte hain, taaki scam-call roleplay asli lage.

## Pixabay "voice over" clips ke baare me sach

https://pixabay.com/videos/search/voice%20over/ par stock clips hain —
log voice-over record karte hue. Ye hamari script **nahi bol sakte**.
Script bulwane ke liye free TTS chahiye, jo neeche hai. Pixabay clips
character/background ke liye hain (docs/pixabay-characters.md).

## Option A — edge-tts (free, no key, internet chahiye)

    pip install edge-tts
    python -m generator --topic "Fake Bank Call" --roleplay --voice edge

Hindi voices: host/narrator = hi-IN-MadhurNeural (male),
guest = hi-IN-SwaraNeural (female), villain = Madhur with deep pitch
and slow rate. Koi API key nahi, koi paisa nahi.

## Option B — Piper (free, fully offline)

1. Piper install karo: https://github.com/rhasspy/piper
2. Hindi voice model (.onnx) download karo (Piper voices repo).
3. `.env` me set karo:
   PIPER_MODEL_HOST=path/to/hi-model.onnx
   PIPER_MODEL_GUEST=path/to/other-model.onnx
   PIPER_MODEL_VILLAIN=path/to/hi-model.onnx
4. `python -m generator --topic "Fake Bank Call" --roleplay --voice piper`

## Apni dialogue script

    python -m generator --topic "Fake Bank Call" --script examples/roleplay-scam-call.md

Format: `[Overlay] SPEAKER: line` — speaker HOST, GUEST, VILLAIN ya
NARRATOR. Bina tag wali line host bolega.

## Fallback

Koi voice engine na mile to video demo music bed ke saath banta hai aur
result me saaf likha aata hai — jhoothi voice kabhi nahi.

## Screen par kaun dikhega (cast)

Roleplay me bolne wala character screen par dikhta hai, naam chip ke
saath: HOST beats par selected host (`--cast fb-host1` default ya
`fb-host2` / `host1` / `host2`), GUEST beat par guest (kurta +
dupatta), VILLAIN beat par dark-hood villain.
