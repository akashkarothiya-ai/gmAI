"""
Generate daily email briefing from classified emails with enhanced ergonomics.

Feature 2: Refining Daily Briefing Ergonomics
- Date extraction for deadlines
- Action summary extraction
- Intelligent priority sorting
- Enhanced formatting with visual hierarchy
- Collapsible sections for noise reduction
"""

from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from collections import defaultdict
import re

from core.models import ClassificationResult


def extract_deadline_date(subject: str, body: str) -> Optional[str]:
    """
    Extract deadline date from email subject or body.
    
    Args:
        subject: Email subject
        body: Email body (cleaned)
        
    Returns:
        ISO format date string (YYYY-MM-DD) or None if no date found
    """
    text = f"{subject} {body[:500]}".lower()  # Limit body to first 500 chars
    
    # Common date patterns
    patterns = [
        # Month Day, Year (Jan 15, 2025 or January 15, 2025)
        r'(jan|january|feb|february|mar|march|apr|april|may|jun|june|jul|july|aug|august|sep|september|oct|october|nov|november|dec|december)\s+(\d{1,2}),?\s+(\d{4})',
        # DD-MM-YYYY or DD/MM/YYYY
        r'(\d{1,2})[-/](\d{1,2})[-/](\d{4})',
        # YYYY-MM-DD (ISO format)
        r'(\d{4})[-/](\d{1,2})[-/](\d{1,2})',
        # Due by Month Day
        r'due\s+by\s+(jan|january|feb|february|mar|march|apr|april|may|jun|june|jul|july|aug|august|sep|september|oct|october|nov|november|dec|december)\s+(\d{1,2})',
    ]
    
    month_map = {
        'jan': 1, 'january': 1, 'feb': 2, 'february': 2, 'mar': 3, 'march': 3,
        'apr': 4, 'april': 4, 'may': 5, 'jun': 6, 'june': 6,
        'jul': 7, 'july': 7, 'aug': 8, 'august': 8, 'sep': 9, 'september': 9,
        'oct': 10, 'october': 10, 'nov': 11, 'november': 11, 'dec': 12, 'december': 12
    }
    
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            try:
                groups = match.groups()
                
                # Month Day, Year format
                if len(groups) == 3 and groups[0].isalpha():
                    month = month_map.get(groups[0])
                    day = int(groups[1])
                    year = int(groups[2])
                    date = datetime(year, month, day)
                    return date.strftime("%Y-%m-%d")
                
                # DD-MM-YYYY format
                elif len(groups) == 3 and groups[0].isdigit() and int(groups[0]) <= 31:
                    day = int(groups[0])
                    month = int(groups[1])
                    year = int(groups[2])
                    date = datetime(year, month, day)
                    return date.strftime("%Y-%m-%d")
                
                # YYYY-MM-DD format
                elif len(groups) == 3 and len(groups[0]) == 4:
                    year = int(groups[0])
                    month = int(groups[1])
                    day = int(groups[2])
                    date = datetime(year, month, day)
                    return date.strftime("%Y-%m-%d")
                
                # Due by Month Day (assume current year)
                elif len(groups) == 2:
                    month = month_map.get(groups[0])
                    day = int(groups[1])
                    year = datetime.now().year
                    date = datetime(year, month, day)
                    return date.strftime("%Y-%m-%d")
                    
            except (ValueError, TypeError):
                continue
    
    return None


def extract_action_summary(subject: str) -> Optional[str]:
    """
    Extract concise action summary from subject.
    
    Args:
        subject: Email subject
        
    Returns:
        Action summary or None
    """
    subject_lower = subject.lower()
    
    # Action keywords mapping
    action_patterns = [
        (r'(confirm|confirmation)', 'Confirm'),
        (r'(respond|response\s+required)', 'Respond'),
        (r'(verify|verification)', 'Verify'),
        (r'(review|action\s+required)', 'Review'),
        (r'(approve|approval)', 'Approve'),
        (r'(schedule|rsvp)', 'Schedule'),
        (r'(update|complete)', 'Update'),
        (r'(pay|payment\s+due)', 'Pay'),
        (r'(submit|submission)', 'Submit'),
    ]
    
    for pattern, action in action_patterns:
        if re.search(pattern, subject_lower):
            return action
    
    return None


def calculate_urgency_score(result: ClassificationResult, body: str = "") -> float:
    """
    Calculate urgency score based on category, confidence, and deadline proximity.
    
    Args:
        result: Classification result
        body: Email body for context
        
    Returns:
        Urgency score (0.0 to 1.0, higher = more urgent)
    """
    score = 0.0
    
    # Base score by category
    category_weight = {
        'ACTION': 0.5,
        'DEADLINE': 0.4,
        'TRANSACTION': 0.3,
        'FYI': 0.1,
        'IGNORE': 0.0
    }
    score += category_weight.get(result.category, 0.1)
    
    # Confidence boost (up to +0.3)
    score += result.confidence * 0.3
    
    # Deadline proximity boost (up to +0.2)
    if result.extracted_date:
        try:
            deadline = datetime.strptime(result.extracted_date, "%Y-%m-%d")
            days_until = (deadline - datetime.now()).days
            if days_until <= 1:
                score += 0.2  # Due today/tomorrow - very urgent
            elif days_until <= 3:
                score += 0.15  # Due in 3 days - urgent
            elif days_until <= 7:
                score += 0.1  # Due this week - moderately urgent
        except ValueError:
            pass
    
    return min(score, 1.0)


def sort_by_priority(results: List[ClassificationResult], category: str) -> List[ClassificationResult]:
    """
    Sort results by priority based on category.
    
    Args:
        results: List of classification results
        category: Category to sort
        
    Returns:
        Sorted list of results
    """
    if category == 'ACTION':
        # Sort by urgency score descending, then confidence descending
        return sorted(results, key=lambda x: (x.urgency_score, x.confidence), reverse=True)
    
    elif category == 'DEADLINE':
        # Sort by date ascending (soonest first), then urgency descending
        def deadline_key(x):
            if x.extracted_date:
                try:
                    date = datetime.strptime(x.extracted_date, "%Y-%m-%d")
                    return (date, -x.urgency_score)
                except ValueError:
                    pass
            return (datetime.max, -x.urgency_score)
        return sorted(results, key=deadline_key)
    
    else:
        # Sort by confidence descending
        return sorted(results, key=lambda x: x.confidence, reverse=True)


def format_deadline_display(date_str: str) -> str:
    """
    Format deadline date for display with days remaining.
    
    Args:
        date_str: ISO format date string
        
    Returns:
        Formatted string like "Jan 15, 2025 (3 days)"
    """
    try:
        date = datetime.strptime(date_str, "%Y-%m-%d")
        days_until = (date - datetime.now()).days
        
        # Format date
        formatted_date = date.strftime("%b %d, %Y")
        
        # Add days remaining
        if days_until < 0:
            return f"{formatted_date} (OVERDUE)"
        elif days_until == 0:
            return f"{formatted_date} (TODAY)"
        elif days_until == 1:
            return f"{formatted_date} (Tomorrow)"
        else:
            return f"{formatted_date} ({days_until} days)"
    except ValueError:
        return date_str


def get_urgency_indicator(urgency_score: float) -> str:
    """
    Get urgency indicator emoji based on score.
    
    Args:
        urgency_score: Score from 0.0 to 1.0
        
    Returns:
        Emoji indicator
    """
    if urgency_score >= 0.8:
        return "🔥"  # High urgency
    elif urgency_score >= 0.6:
        return "⚡"  # Important
    else:
        return "ℹ️"  # Normal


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
    Build enhanced daily email briefing with improved ergonomics.
    
    Args:
        grouped: Dictionary of category -> list of results
        user_name: User's name for personalization
        
    Returns:
        Formatted briefing text
    """
    lines = []
    today = datetime.now().strftime("%d %b %Y")
    time = datetime.now().strftime("%I:%M %p")
    
    # Header
    lines.append(f"Good morning {user_name} ☀️")
    lines.append(f"📅 {today} | {time}")
    lines.append("")
    
    # Summary section
    lines.append("=" * 60)
    lines.append("📊 INBOX SUMMARY")
    lines.append("=" * 60)
    
    total = sum(len(emails) for emails in grouped.values())
    lines.append(f"Total: {total} emails processed")
    
    if "ACTION" in grouped:
        lines.append(f"  🔴 {len(grouped['ACTION'])} require action")
    if "DEADLINE" in grouped:
        lines.append(f"  ⏰ {len(grouped['DEADLINE'])} have deadlines")
    if "TRANSACTION" in grouped:
        lines.append(f"  💰 {len(grouped['TRANSACTION'])} transactions")
    if "FYI" in grouped:
        lines.append(f"  ℹ️ {len(grouped['FYI'])} informational")
    if "IGNORE" in grouped:
        lines.append(f"  🚫 {len(grouped['IGNORE'])} filtered")
    
    lines.append("")
    
    # Top Priority Section
    all_items = []
    for category, results in grouped.items():
        if category != 'IGNORE':
            all_items.extend(results)
    
    # Sort all items by urgency
    top_items = sorted(all_items, key=lambda x: x.urgency_score, reverse=True)[:3]
    
    if top_items and any(item.urgency_score > 0.6 for item in top_items):
        lines.append("=" * 60)
        lines.append("🔥 TOP PRIORITY")
        lines.append("=" * 60)
        for i, item in enumerate(top_items, 1):
            if item.urgency_score > 0.6:
                urgency_label = "HIGH" if item.urgency_score >= 0.8 else "IMPORTANT"
                lines.append(f"{i}. {item.subject} [{urgency_label}]")
                if item.action_summary:
                    lines.append(f"   → Action: {item.action_summary}")
                if item.extracted_date:
                    lines.append(f"   → Due: {format_deadline_display(item.extracted_date)}")
                lines.append("")
        lines.append("")
    
    # ACTION Section
    if "ACTION" in grouped:
        sorted_actions = sort_by_priority(grouped["ACTION"], "ACTION")
        lines.append("=" * 60)
        lines.append(f"🔴 ACTION REQUIRED ({len(sorted_actions)})")
        lines.append("=" * 60)
        
        for i, result in enumerate(sorted_actions, 1):
            urgency_label = "HIGH" if result.urgency_score >= 0.8 else "IMPORTANT" if result.urgency_score >= 0.6 else "NORMAL"
            lines.append(f"{i}. [{urgency_label}] {result.subject}")
            lines.append(f"   Confidence: {result.confidence:.0%} | Classifier: {result.classifier_type}")
            if result.action_summary:
                lines.append(f"   → {result.action_summary}")
            lines.append("")
        
        lines.append("")
    
    # DEADLINE Section
    if "DEADLINE" in grouped:
        sorted_deadlines = sort_by_priority(grouped["DEADLINE"], "DEADLINE")
        lines.append("=" * 60)
        lines.append(f"⏰ DEADLINES ({len(sorted_deadlines)})")
        lines.append("=" * 60)
        
        for i, result in enumerate(sorted_deadlines, 1):
            lines.append(f"{i}. {result.subject}")
            if result.extracted_date:
                lines.append(f"   Due: {format_deadline_display(result.extracted_date)}")
            lines.append("")
        
        lines.append("")
    
    # TRANSACTION Section
    if "TRANSACTION" in grouped:
        sorted_transactions = sort_by_priority(grouped["TRANSACTION"], "TRANSACTION")
        lines.append("=" * 60)
        lines.append(f"💰 TRANSACTIONS ({len(sorted_transactions)})")
        lines.append("=" * 60)
        
        # Show top 5, collapse rest
        display_count = min(5, len(sorted_transactions))
        for i, result in enumerate(sorted_transactions[:display_count], 1):
            lines.append(f"{i}. {result.subject}")
        
        if len(sorted_transactions) > 5:
            lines.append(f"   [+] {len(sorted_transactions) - 5} more transactions...")
        
        lines.append("")
        lines.append("")
    
    # FYI Section
    if "FYI" in grouped:
        sorted_fyi = sort_by_priority(grouped["FYI"], "FYI")
        lines.append("=" * 60)
        lines.append(f"ℹ️ FYI ({len(sorted_fyi)})")
        lines.append("=" * 60)
        
        # Show top 3, collapse rest
        display_count = min(3, len(sorted_fyi))
        for i, result in enumerate(sorted_fyi[:display_count], 1):
            lines.append(f"• {result.subject}")
        
        if len(sorted_fyi) > 3:
            lines.append(f"   [+] View {len(sorted_fyi) - 3} more...")
        
        lines.append("")
        lines.append("")
    
    # IGNORE Section (collapsed)
    if "IGNORE" in grouped:
        lines.append("=" * 60)
        lines.append(f"🚫 FILTERED & IGNORED ({len(grouped['IGNORE'])})")
        lines.append("=" * 60)
        lines.append("Promotional, notifications, and low-priority emails")
        lines.append("   [+] View filtered emails")
        lines.append("")
        lines.append("")
    
    # Footer
    lines.append("=" * 60)
    lines.append(f"🤖 gmAI | Processed at {time}")
    lines.append("=" * 60)
    
    return "\n".join(lines)