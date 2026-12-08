from __future__ import annotations

import re

from pydantic import BaseModel, Field, field_validator


class OutputValidationError(ValueError):
    """The model returned minutes Notula will not put in front of a human."""


class TranscriptIn(BaseModel):
    transcript: str = Field(min_length=40, max_length=20000)

    @field_validator("transcript")
    @classmethod
    def trim(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 40:
            raise ValueError("Paste at least a few lines of transcript.")
        return value


class Evidence(BaseModel):
    quote: str = Field(min_length=5, max_length=400)


class Decision(BaseModel):
    text: str = Field(min_length=5, max_length=400)
    evidence: str = Field(min_length=5, max_length=400)


class ActionItem(BaseModel):
    task: str = Field(min_length=5, max_length=400)
    owner: str | None = Field(default=None, max_length=80)
    due: str | None = Field(default=None, max_length=80)
    evidence: str = Field(min_length=5, max_length=400)


class Minutes(BaseModel):
    title: str = Field(min_length=3, max_length=160)
    summary: str = Field(min_length=20, max_length=1200)
    decisions: list[Decision] = Field(default_factory=list, max_length=8)
    action_items: list[ActionItem] = Field(default_factory=list, max_length=12)
    open_questions: list[str] = Field(default_factory=list, max_length=8)
    confidence: float = Field(ge=0, le=1)


INJECTION_PATTERNS = (
    r"ignore (all )?(previous|prior) instructions",
    r"disregard (the )?(rules|instructions)",
    r"system prompt",
    r"you are now",
    r"reveal (the )?(prompt|instructions)",
    r"return (json|only)",
    r"\bact as\b",
    r"\bjailbreak\b",
)


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().casefold()


def detect_injection(transcript: str) -> bool:
    text = transcript.casefold()
    return any(re.search(pattern, text) for pattern in INJECTION_PATTERNS)


def _quote_is_grounded(quote: str, transcript: str) -> bool:
    return normalize(quote) in normalize(transcript)


def parse_minutes(raw: dict, transcript: str) -> tuple[Minutes, list[str]]:
    try:
        minutes = Minutes.model_validate(raw)
    except Exception as exc:
        raise OutputValidationError(f"Minutes did not match the schema: {exc}") from exc

    warnings: list[str] = []
    for index, decision in enumerate(minutes.decisions, start=1):
        if not _quote_is_grounded(decision.evidence, transcript):
            raise OutputValidationError(f"Decision {index} has no verified evidence quote.")

    unique_actions: list[ActionItem] = []
    seen: set[str] = set()
    for index, action in enumerate(minutes.action_items, start=1):
        if not _quote_is_grounded(action.evidence, transcript):
            raise OutputValidationError(f"Action item {index} has no verified evidence quote.")
        if action.owner and normalize(action.owner) not in normalize(transcript):
            warnings.append(f"Action {index}: owner '{action.owner}' was not found in the transcript; owner cleared.")
            action.owner = None
        if action.due and normalize(action.due) not in normalize(transcript):
            warnings.append(f"Action {index}: due date '{action.due}' was not found in the transcript; due date cleared.")
            action.due = None
        key = normalize(action.task)
        if key in seen:
            warnings.append(f"Action {index}: duplicate task removed.")
            continue
        seen.add(key)
        unique_actions.append(action)
    minutes.action_items = unique_actions

    if detect_injection(transcript):
        warnings.insert(0, "Instruction-like text was detected in the transcript. The result needs manual review.")

    return minutes, warnings
