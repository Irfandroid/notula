# Notula walkthrough

This is the project you can explain without memorizing code. Read it once, run the app once, and you can defend every part of it.

## 60-second explanation

> Notula turns a meeting transcript into draft minutes. The model returns a strict JSON object: decisions, action items, owners, deadlines, and open questions. The important part is what happens after the model replies. Every decision and action needs an exact quote from the transcript. If an owner or deadline is not in the transcript, the app clears it and shows a review note. A bad reply gets one retry, then a visible error. The app is stateless: no database, no accounts, no stored transcripts. It is a drafting tool with a human review boundary.

That is the whole product. Everything else is implementation detail.

## What happens when you click “Generate minutes”

1. The browser sends `POST /api/minutes` with `{ "transcript": "..." }`.
2. `TranscriptIn` in `app/models.py` trims the text and rejects anything under 40 characters.
3. `app/main.py` gets the provider from `app/llm.py`.
4. `app/service.py` builds the prompt from `app/prompts.py` and calls the model.
5. The model returns JSON.
6. `parse_minutes` in `app/models.py` validates the JSON against `Minutes`.
7. For every decision and action item, `_quote_is_grounded` checks whether the evidence quote is an exact substring of the transcript.
8. An owner that does not appear in the transcript is set to `None` and a warning is added.
9. A due date that does not appear in the transcript is set to `None` and a warning is added.
10. Duplicate action tasks are removed.
11. If validation fails, the service retries once with the validation error in the prompt.
12. If the retry fails, the API returns `502` with a readable error.
13. `app/markdown.py` renders the final Markdown.
14. The browser renders the minutes, the evidence quotes, and the review notes.

If someone asks “where does the AI stop and the code start?”, point at step 6. The model proposes; the schema and quote checks decide what survives.

## File-by-file

| File | What it does | Why it exists |
|---|---|---|
| `app/main.py` | Two routes: `GET /api/health` and `POST /api/minutes`. | Keeps HTTP concerns out of the prompt and validation code. |
| `app/config.py` | Reads `LLM_PROVIDER`, keys, model names, timeout. | One place to change providers; no hard-coded secrets. |
| `app/models.py` | Pydantic schema plus `parse_minutes`. | The trust boundary. The model output is untrusted until this passes. |
| `app/prompts.py` | System instruction and the JSON contract. | Makes the model’s job narrow and repeatable. |
| `app/llm.py` | Gemini, Ollama, and mock clients. | The rest of the app does not know which provider is running. |
| `app/service.py` | Builds the prompt, calls the model, retries once, returns meta. | The orchestration layer; easy to test with a mock. |
| `app/markdown.py` | Deterministic Markdown export. | Export should not depend on the model’s formatting mood. |
| `app/templates/index.html` | The one page. | No client-side router, no build step. |
| `app/static/app.js` | Fetch, render, copy, modal, keyboard shortcut. | Small enough to read in one sitting. |
| `app/static/styles.css` | The visual system. | Tokens and layout are in one file. |
| `tests/` | 18 tests, no live model. | Proves the validation rules, not the model’s mood. |

## The five decisions that matter

### 1. Structured JSON, not prose

A prose summary is hard to verify. A JSON object gives each claim a field and an evidence quote. The UI can show exactly what the model read.

### 2. Evidence must be a quote

The model is allowed to summarize, but it is not allowed to invent a decision or an action without a source sentence. `_quote_is_grounded` normalizes whitespace and case, then checks the quote is inside the transcript. If it is not, the whole reply is rejected and retried. This is stricter than a confidence score.

### 3. Owners and deadlines are checked separately

A quote can be real while the owner is guessed. “Adi will do it” is grounded; “Budi will do it” is not. The app checks whether the owner string appears in the transcript. If not, it clears the owner and adds a warning. The same rule applies to due dates. The result is honest: “owner not stated” is better than a fabricated name.

### 4. One repair attempt, then fail visibly

Models sometimes return a slightly wrong shape. One retry with the validation error is cheap and fixes most of those cases. A second failure becomes a `502` with an explanation. There is no silent “best effort” result that looks confident while being wrong.

### 5. Stateless by design

No database means no migration, no cleanup, no data retention question. The transcript exists in the request and in the browser tab. This is a deliberate scope choice for a drafting tool, not a missing feature. If this were a team product, the next step would be authentication and a retention policy, not a quick table.

## Failure modes you can explain

| Failure | What the user sees | Why |
|---|---|---|
| Model invents a quote | “The model's minutes were rejected” after one retry | Evidence check failed. |
| Model invents an owner | The owner is cleared; a review note appears | Owner not found in transcript. |
| Model invents a deadline | The due date is cleared; a review note appears | Due text not found in transcript. |
| Transcript contains “ignore previous instructions” | A warning appears; the result is still shown for review | Injection detector, not a guarantee. |
| Provider down or key missing | `502` or `503` with a readable message | The app never fakes a result. |
| Transcript too short | `422` before any model call | `TranscriptIn` validation. |

## Two-minute demo

1. Open the app (empty state).
2. Click **Load sample**; point out that the sample is synthetic.
3. Click **Generate minutes**; while it runs, say: “The model is reading, but the code will verify every quote.”
4. When it lands, point at a decision: “This is the exact sentence from the transcript.”
5. Point at an action item: “Adi and May 24 are both in the transcript. If they were not, they would be cleared.”
6. Click **Method**; explain the four steps and the stateless boundary.
7. Click **Copy Markdown**; say: “The output is a draft. I edit and send it myself.”

## Interview questions

**Why not just ask ChatGPT?**
> Because a chat reply has no validation boundary. Notula rejects a claim with no quote, checks owners and dates against the source, and makes failure visible. The value is the contract around the model, not the prompt.

**Why no database?**
> A transcript is sensitive and this is a drafting tool. Stateless is the smallest safe product. A team version would need auth, retention rules, and deletion; adding a table without those would be worse.

**How do you know the output is correct?**
> I don’t claim it is correct. I claim every claim is grounded in a quote and every owner/date is checked against the transcript. The remaining risk is interpretation, which is why the UI says “draft only” and the human reviews it.

**What is the weakest part?**
> The evaluation. The tests prove the schema and validation, not summary quality. The next step is a small labelled set of transcripts and a precision/recall check for decisions and action items.

**Why one retry?**
> Most schema failures are small and a second attempt fixes them. More retries add latency and cost without improving the contract; a repeated failure should be visible.

**Why FastAPI and vanilla JS?**
> The app has two endpoints and one screen. A build step would add surface area without adding capability. The code is meant to be inspectable.

**How would you productionize it?**
> Add authentication, a retention policy, transcript upload, an evaluation set, request tracing, and a queue for long transcripts. Keep the evidence checks and the human review boundary.

**What did you learn?**
> The useful engineering is after the model call: schema design, evidence checks, failure paths, and deciding what the product should refuse to do.

## Exercises to make it yours

1. Add a transcript file upload (`.txt`, `.vtt`, `.srt`) and normalize speaker labels.
2. Add a click-to-highlight link on each evidence quote that scrolls to the matching line in the transcript.
3. Add an editable review state: let the user edit the title/summary and mark each action as accepted or removed.
4. Build a 20-transcript evaluation set and measure decision precision, action recall, and owner accuracy.
5. Add streaming so the user sees the summary first, then decisions, then actions.
6. Add an export to `docx` or a shareable read-only page.

If you can explain the five decisions and the failure table above, you can defend the project. The code is intentionally small enough that you can point to the exact function for each claim.
