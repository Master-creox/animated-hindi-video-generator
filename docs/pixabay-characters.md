# Free 2D characters from Pixabay

Akash's idea: use free 2D character clips from
https://pixabay.com/videos/search/2d%20character/ inside generated videos.

## License (checked 2026-12-21)

Pixabay Content License (https://pixabay.com/service/license-summary/):

- ✅ Use content for free, including commercially
- ✅ Modify or adapt it into new works (our videos qualify)
- ✅ No attribution required (credit is still appreciated — we save it)
- ❌ **No selling or distributing content on a standalone basis** —
  i.e. the raw clip files must not be bundled in this repo, shared as
  a stock pack, or re-uploaded unchanged.

So this generator **never bundles stock files**. It fetches a clip at
runtime with your own free API key, caches it in `.cache/pixabay/`
(git-ignored), composites it into the scene, and writes the credit
(author + Pixabay page URL) into the output `result.json`.

## Option A — Pixabay API (automatic)

1. Create a free Pixabay account and get an API key:
   https://pixabay.com/api/docs/
2. Put it in `.env`: `PIXABAY_API_KEY=your-key`
   (optional: `CHARACTER_QUERY=2d character animation`)
3. Run: `python -m generator --topic "Subah jaldi uthna" --field motivation --character pixabay`

Search responses are cached 24 hours and downloads are cached locally,
per Pixabay API rules. No mass downloading — one clip per video.

## Option B — download yourself (no key)

Download clips from the Pixabay website and drop the `.mp4` files into
`assets/local/` (git-ignored). Then `--character local` (or `auto`)
composites them in, cycling through the folder per beat.

## Modes

`--character auto` (default): local clips if present, else Pixabay if a
key is set, else the built-in drawn host. `--character none`: always
the built-in host. In `--demo` mode only local clips are used (offline).

Note: stock characters won't match our locked host (black coat,
glasses) and most clips have their own background, so the clip is
composited as a framed panel inside the scene, not cut out.
