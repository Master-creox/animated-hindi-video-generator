# Contributing

Thanks for your interest in improving this Hindi animated video generator.

## Ground rules

- **Use your own keys and limits.** Generation must run on the contributor's/user's own provider keys. Never commit a real API key, token, or `.env` file — copy `.env.example` to `.env` locally and keep it out of git.
- Keep changes focused: one fix or feature per pull request, with a clear title and description.
- Do not add copyrighted music, images, fonts, or video clips. Runtime-fetched stock media must come through the user's own provider account/key.
- Respect the existing style: Hindi/Hinglish scripts, vertical 1080x1920 output, and clear captions.

## Before opening a pull request

1. Install dependencies from `requirements.txt` (and `requirements-optional.txt` only if your change needs it).
2. Run the existing tests in `tests/` and make sure they pass.
3. If you change generation behaviour, describe the before/after in the PR and note which provider you tested with (offline/mock tests are fine — say so honestly).
4. Update the README or `docs/` when behaviour or setup steps change.

## Reporting bugs

Open an issue with: what you ran, what you expected, what actually happened, and your OS/Python version. Remove any API keys or personal data from logs before posting.
