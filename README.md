# Notula

[![CI](https://github.com/Irfandroid/notula/actions/workflows/ci.yml/badge.svg)](https://github.com/Irfandroid/notula/actions/workflows/ci.yml)

**Meeting transcripts into minutes you can defend.**

Notula reads one transcript, pulls out decisions and action items, and attaches the exact sentence behind every claim. It clears owners and deadlines that are not in the transcript. You review the evidence before sharing anything.

![Notula empty state](docs/empty.png)
![Notula minutes](docs/minutes.png)

On mobile, the transcript and minutes stack:

![Notula on mobile](docs/mobile.png)

## Why this exists

Most meeting tools are optimized for speed: summarize, generate, send. That is the wrong default for minutes, because a confident owner or deadline that was never said is worse than no minutes at all.

Notula takes the opposite position:

- The model must return a fixed JSON schema.
- Every decision and action item needs an exact quote from the transcript.
- An owner must appear in the transcript, or it is cleared.
- A due date must be stated, or it is cleared.
- A bad model reply gets one repair attempt, then a visible failure. No silent fallback.
- Nothing is stored. There is no database and no account.

## Features

- Paste a transcript, or load the synthetic sample.
- Structured minutes: title, summary, decisions, action items, open questions, confidence.
- Quote verification against the original transcript.
- Owner and deadline validation with review notes when a field is cleared.
- Prompt-injection detection, surfaced as a warning.
- Copy-ready Markdown export.
- Gemini, Ollama, and deterministic mock providers.
- Responsive, keyboard-friendly UI with reduced-motion support.

## Quick start

Python 3.11+.

```powershell
cd 02-ai/notula
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Put GEMINI_API_KEY in .env, or set LLM_PROVIDER=ollama.
python -m uvicorn app.main:app --port 8020
```

Open <http://127.0.0.1:8020>, click **Load sample**, then **Generate minutes**.

### Providers

- `gemini` — default `gemini-3.5-flash-lite`; needs `GEMINI_API_KEY`.
- `ollama` — local model at `OLLAMA_BASE_URL`, default `qwen2.5:0.5b`.
- `mock` — deterministic test provider; not useful for the UI.

The API key stays on the server. The browser never sees it.

## How it works

1. The transcript is wrapped as untrusted data and sent with a strict JSON contract.
2. The reply is validated against the Pydantic schema.
3. Every decision and action item must contain an evidence quote that is an exact substring of the transcript.
4. An owner or due date that does not appear in the transcript is cleared, and a review note is added.
5. A failed reply gets one retry with the validation error attached. A second failure becomes a visible `502`, not a guess.
6. The UI shows the draft, the verified quotes, and the review notes. You copy the Markdown and edit it before sharing.

The whole path is in [`app/service.py`](app/service.py) and [`app/models.py`](app/models.py).

## API

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/health` | Provider and configuration status |
| `POST` | `/api/minutes` | `{ "transcript": "..." }` → minutes, warnings, Markdown, meta |

## Tests

```powershell
python -m pytest -q
python -m ruff check .
```

The suite covers grounded evidence, rejected claims, owner and due-date validation, duplicate actions, prompt-injection detection, the repair retry, missing provider configuration, the HTTP surface, and Markdown export. It never calls a live model; `MockLLM` supplies controlled replies.

## Project map

```
app/
  main.py          FastAPI app and two endpoints
  config.py        environment settings
  models.py        JSON schema + evidence/owner/due validation
  prompts.py       the model contract and untrusted-data boundary
  llm.py           Gemini, Ollama, mock providers
  service.py       generate + repair retry + meta
  markdown.py      deterministic Markdown export
  templates/       one page
  static/          one ES module, CSS, fonts
tests/             pytest suite
docs/              screenshots from the running app
WALKTHROUGH.md     how to explain this project in an interview
DESIGN.md          the visual system and why it looks like this
```

## Limitations

- One transcript at a time; no file upload, speaker diarization, or audio.
- No accounts, database, history, or sharing.
- Model quality depends on the transcript; short or heavily overlapping transcripts produce weaker minutes.
- A quote can be grounded and still be interpreted incorrectly. Human review is required.
- The demo sample is synthetic.

## What I would do next

- Add a small labelled evaluation set: decisions/actions precision and owner accuracy.
- Add transcript upload (`.txt`, `.vtt`, `.srt`) and speaker normalization.
- Add an editable review state before export.
- Add a “citation hover” that scrolls to the quoted line in the transcript.
- Stream the model response so the wait feels shorter.

## License

MIT.
