from __future__ import annotations

import time
import json

from .llm import LLMClient
from .markdown import render_markdown
from .models import Minutes, OutputValidationError, detect_injection, parse_minutes
from .prompts import SYSTEM, build_prompt


def generate_minutes(
    transcript: str,
    llm: LLMClient,
    provider: str,
    model: str,
) -> dict:
    started = time.perf_counter()
    prompt = build_prompt(transcript)

    def parse(raw: dict) -> tuple[Minutes, list[str]]:
        return parse_minutes(raw, transcript)

    try:
        minutes, warnings = parse(llm.generate_json(SYSTEM, prompt))
    except OutputValidationError as first:
        retry = (
            f"{prompt}\n\nYour previous reply was rejected: {first}\n"
            "Fix that exact problem. Return JSON only."
        )
        minutes, warnings = parse(llm.generate_json(SYSTEM, retry))

    elapsed_ms = int((time.perf_counter() - started) * 1000)
    return {
        "minutes": json.loads(minutes.model_dump_json()),
        "warnings": warnings,
        "injection_risk": detect_injection(transcript),
        "markdown": render_markdown(minutes, warnings),
        "meta": {"provider": provider, "model": model, "elapsed_ms": elapsed_ms},
    }
