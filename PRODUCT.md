# Product

Notula is a single-purpose web tool that turns one meeting transcript into draft minutes with verified evidence.

## Users

Operators, project leads, and small teams who leave a meeting with a transcript or rough notes and need to share decisions and actions without inventing owners or deadlines.

## Purpose

Make the first draft of minutes faster without making it less accountable. Success means every decision and action has a source sentence, every owner and deadline is checked against the transcript, and the human can see what the model was unsure about.

## Positioning

A meeting summarizer that refuses unsupported claims. The model reads and drafts; deterministic validation decides what survives; the human decides what to share. Stateless by design.

## Capabilities

- Paste a transcript or load a synthetic sample.
- Get title, summary, decisions, action items, open questions, and confidence.
- See an exact evidence quote for every decision and action.
- See review notes when an owner or due date is cleared.
- Copy the result as Markdown.
- Run against Gemini or a local Ollama model.

## Constraints

- One transcript at a time; no audio upload or diarization.
- No accounts, database, history, or sharing.
- No autonomous sending or workflow action.
- Human review is required; the result is a draft.

## Evidence

The demo transcript is synthetic. No real customer names or meeting notes are included. Screenshots in `docs/` were captured from the running app.
