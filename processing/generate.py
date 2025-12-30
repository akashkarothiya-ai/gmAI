"""Generate daily email briefing from classified emails."""

from typing import Dict, List
from datetime import datetime
from collections import defaultdict

from core.models import ClassificationResult


def group_by_category(results: List[ClassificationResult]) -> Dict[str, List[ClassificationResult]]:
    """
    Group classification results by category.

    Args:
        results: List of ClassificationResult objects

    Returns:
        Dictionary mapping category to list of results
    """
    grouped = defaultdict(list)
    for result in results:
        grouped[result.category].append(result)
    return dict(grouped)


def build_briefing(
        grouped: Dict[str, List[ClassificationResult]],
        user_name: str = "there"
) -> str:
    """
    Build morning email briefing from grouped classifications.

    Args:
        grouped: Dictionary of category -> list of results
        user_name: User's name for personalization

    Returns:
        Formatted briefing text
    """
    lines = []
    today = datetime.now().strftime("%d %b %Y")

    # Header
    lines.append(f"Good morning {user_name} ☀️\n")
    lines.append(f"📅 {today}\n")
    lines.append("Here's your email summary:\n")

    # Count emails
    total = sum(len(emails) for emails in grouped.values())
    lines.append(f"📊 Total: {total} emails\n")

    # ACTION
    if "ACTION" in grouped:
        lines.append("🔴 ACTION REQUIRED")
        for result in grouped["ACTION"]:
            confidence_emoji = "🔥" if result.confidence > 0.9 else "⚡"
            lines.append(f"  {confidence_emoji} {result.subject}: (confidence: {result.confidence:.0%})")
        lines.append("")

    # DEADLINE
    if "DEADLINE" in grouped:
        lines.append("⏰ DEADLINES")
        for result in grouped["DEADLINE"]:
            lines.append(f"  ⏱️ {result.subject}")
        lines.append("")

    # TRANSACTION
    if "TRANSACTION" in grouped:
        lines.append("💰 TRANSACTIONS")
        for result in grouped["TRANSACTION"]:
            lines.append(f"  💳 {result.subject}")
        lines.append("")

    # FYI
    if "FYI" in grouped:
        lines.append("ℹ️ FYI")
        for result in grouped["FYI"]:
            lines.append(f"  📄 {result.subject}")
        lines.append("")

    # IGNORE
    if "IGNORED" in grouped:
        lines.append("IGNORED")
        for result in grouped["IGNORED"]:
            lines.append(f"  📄 {result.subject}")
        lines.append("")

    # Footer
    lines.append("—")
    lines.append("🤖 Powered by gmAI")

    return "\n".join(lines)