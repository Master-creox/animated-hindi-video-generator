# FB-style character asset pack

Our own generated flat 2D cartoon hosts, bundled with the repo so the
generator has a proper Facebook-style character without any API key
or stock download. Transparent PNGs (shipped also as `.png.b64` base64 text so they
survive text-only repo pushes; the generator decodes them in
memory), composited over the rich scenes
with bob / sway / scale animation.

| File | Character | Pose |
| --- | --- | --- |
| `fb-host1-wave.png` | Host 1 — black coat + gold trim, glasses, clean-shaven | wave |
| `fb-host1-point.png` | Host 1 | point / warning |
| `fb-host2-wave.png` | Host 2 — curly hair, teal neon hoodie, no glasses | wave |
| `fb-host2-thumbs.png` | Host 2 | thumbs up |

Use them with `--cast fb-host1` (default) or `--cast fb-host2`.
Drawn vector casts are also available: `--cast host1`, `host2`,
`guest` (female, kurta + dupatta), `villain` (dark hood). In roleplay
mode the speaking character is shown on screen (host beats use the
selected host, guest/villain beats show guest/villain).

These are original generated assets for this project (not stock, not
any real person's face), so bundling them in the repo is fine.
