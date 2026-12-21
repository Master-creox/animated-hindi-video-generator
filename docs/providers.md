# Provider contracts — your keys, your limits

The generator never depends on an AI agent's quota. Each stage can call
a provider **you** configure in `.env` (copy `.env.example`). With no
keys, everything runs offline as an animated demo: template script,
locally rendered moving scenes, generated music bed (no voiceover).

## Script brain — Master CreoX API

```
POST {MASTER_CREOX_API_URL}/api/v1/chat/completions
Authorization: Bearer <MASTER_CREOX_API_KEY>
{"model": "creox", "messages": [{"role": "user", "content": "..."}]}
-> {"reply": "[{\"overlay\": ..., \"narration\": ..., \"scene\": ...}]"}
```

## Moving clips — VIDEO_API_URL

```
POST {VIDEO_API_URL}
Authorization: Bearer <VIDEO_API_KEY>
{"prompt": "...", "duration_seconds": 5, "aspect_ratio": "9:16"}
-> {"video_url": "https://..."}   or raw video bytes
```

Point this at any text-to-video service you have a key for, or a small
proxy you host that translates to that service's native API.

## Scene images — IMAGE_API_URL

```
POST {IMAGE_API_URL}
Authorization: Bearer <IMAGE_API_KEY>
{"prompt": "...", "aspect_ratio": "9:16"}
-> {"image_url": "https://..."}   or raw image bytes
```

Images get a slow zoom so the beat still moves.

## Voice — TTS_API_URL

```
POST {TTS_API_URL}
Authorization: Bearer <TTS_API_KEY>
{"text": "...", "voice": "default", "language": "hi-IN"}
-> {"audio_url": "https://..."}   or raw audio bytes
```

## Fallback order (per beat)

1. Video provider clip (mode `moving`)
2. Image provider + zoom
3. Local animated scene (always available, every beat moving)

Script falls back brain -> field template. Voice falls back TTS ->
generated music bed. A provider failure never kills the run; it is
logged and the local path finishes the video.

## Honest limits

- Offline demo scenes are simple flat-shape animation with text, not
  AI-generated cartoon footage. Full AI quality needs a video/image
  provider key and a TTS key.
- Template scripts are structurally sound but generic; the brain API
  (or your own editing of `script.md`) makes them topic-specific.
- Fact-checking is still on you for news/law topics; templates never
  invent statistics, and the cyber-safety template only states the
  standard 1930 / cybercrime.gov.in reporting route.
