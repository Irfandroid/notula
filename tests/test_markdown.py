from __future__ import annotations

from app.markdown import render_markdown
from app.models import Minutes


def test_markdown_contains_evidence_and_action_table():
    minutes = Minutes.model_validate(
        {
            "title": "Launch review",
            "summary": "The team split the launch and assigned the first release.",
            "decisions": [{"text": "Split the launch", "evidence": "we split the launch"}],
            "action_items": [
                {"task": "Finish SSO", "owner": "Adi", "due": "May 24", "evidence": "finish SSO by May 24"}
            ],
            "open_questions": ["Who signs off?"],
            "confidence": 0.8,
        }
    )
    text = render_markdown(minutes, ["Owner not found."])
    assert "# Launch review" in text
    assert "| Finish SSO | Adi | May 24 |" in text
    assert "we split the launch" in text
    assert "## Review notes" in text
    assert "Owner not found." in text
