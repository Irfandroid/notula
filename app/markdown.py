from __future__ import annotations

from .models import Minutes


def _cell(value: str | None) -> str:
    if not value:
        return "—"
    return value.replace("|", "\\|").replace("\n", " ").strip()


def render_markdown(minutes: Minutes, warnings: list[str]) -> str:
    lines = [f"# {minutes.title}", "", minutes.summary, ""]

    lines.append("## Decisions")
    if minutes.decisions:
        for index, decision in enumerate(minutes.decisions, start=1):
            lines.append(f"{index}. **{decision.text}**")
            lines.append(f"   > {decision.evidence}")
    else:
        lines.append("_None recorded._")
    lines.append("")

    lines.append("## Action items")
    if minutes.action_items:
        lines.append("| Task | Owner | Due |")
        lines.append("|---|---|---|")
        for action in minutes.action_items:
            lines.append(f"| {_cell(action.task)} | {_cell(action.owner)} | {_cell(action.due)} |")
        lines.append("")
        for action in minutes.action_items:
            lines.append(f"- **{action.task}** — evidence: “{action.evidence}”")
    else:
        lines.append("_None recorded._")
    lines.append("")

    lines.append("## Open questions")
    if minutes.open_questions:
        lines.extend(f"- {question}" for question in minutes.open_questions)
    else:
        lines.append("_None recorded._")
    lines.append("")

    if warnings:
        lines.append("## Review notes")
        lines.extend(f"- {warning}" for warning in warnings)
        lines.append("")

    lines.append(f"_Draft minutes · model confidence {minutes.confidence:.0%} · human review required._")
    return "\n".join(lines).strip() + "\n"
