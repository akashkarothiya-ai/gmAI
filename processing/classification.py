"""Email classification system with rule-based and AI-based classifiers."""

from typing import Literal
from datetime import datetime

from core.models import CleanedEmail, ClassificationResult
from llm.factory import get_llm_provider
from llm.prompt import CLASSIFICATION_PROMPT

# Classification categories
CategoryType = Literal["ACTION", "DEADLINE", "TRANSACTION", "FYI", "IGNORE"]

# Rule-based keyword lists
IGNORE_SENDERS = [

    "notifications",
    "donotreply",
    "automated",
]

IGNORE_SUBJECT_KEYWORDS = [
    "newsletter",
    "unsubscribe",
    "people you may know",
    "you appeared in",
    "recommended for you",
    "weekly digest",
]

DEADLINE_KEYWORDS = [
    "deadline",
    "due date",
    "expires",
]

ACTION_KEYWORDS = [
    "action required",
    "please respond",
    "rsvp",
    "approval needed",
    "review required",
    "job alert",
    "interview",
]

TRANSACTION_KEYWORDS = [
    "receipt",
    "invoice",
    "payment",
    "order confirmation",
    "shipped",
    "delivery",
    "subscription",
    "refund",
    "transaction",
]


def rule_based_classify(email: CleanedEmail) -> ClassificationResult | None:
    """
    Classify email using keyword-based rules.
    Fast and deterministic - runs before AI classification.

    Args:
        email: CleanedEmail object

    Returns:
        ClassificationResult if rule matches, None if no rule applies
    """
    # Get email data
    subject = email.original.subject.lower()
    body = email.cleaned_body.lower()
    sender = email.original.sender.lower()

    # Rule 1: IGNORE - Check sender patterns
    if any(pattern in sender for pattern in IGNORE_SENDERS):
        return ClassificationResult(
            email_id=email.original.id,
            category="IGNORE",
            subject=email.original.subject,  # Use original case
            confidence=1.0,
            classifier_type="rule_based"
        )

    # Rule 2: IGNORE - Check subject patterns
    if any(keyword in subject for keyword in IGNORE_SUBJECT_KEYWORDS):
        return ClassificationResult(
            email_id=email.original.id,
            category="IGNORE",
            subject=email.original.subject,  # Use original case
            confidence=1.0,
            classifier_type="rule_based"
        )

    # Rule 3: TRANSACTION - Check for transaction keywords
    if any(keyword in subject for keyword in TRANSACTION_KEYWORDS):
        return ClassificationResult(
            email_id=email.original.id,
            category="TRANSACTION",
            subject=email.original.subject,  # Use original case
            confidence=0.95,
            classifier_type="rule_based"
        )

    # Rule 4: DEADLINE - Check for deadline keywords
    if any(keyword in body for keyword in DEADLINE_KEYWORDS):
        return ClassificationResult(
            email_id=email.original.id,
            category="DEADLINE",
            subject=email.original.subject,  # Use original case
            confidence=0.9,
            classifier_type="rule_based"
        )

    # Rule 5: ACTION - Check for action keywords
    if any(keyword in body or keyword in subject for keyword in ACTION_KEYWORDS):
        return ClassificationResult(
            email_id=email.original.id,
            category="ACTION",
            subject=email.original.subject,  # Use original case
            confidence=0.95,
            classifier_type="rule_based"
        )

    # No rule matched
    return None


def ai_classify(email: CleanedEmail) -> ClassificationResult:
    """
    Classify email using LLM (AI-based classification).
    Used as fallback when rule-based classification doesn't match.

    Args:
        email: CleanedEmail object

    Returns:
        ClassificationResult with AI-generated label
    """
    # Get LLM provider from factory
    llm = get_llm_provider()

    # Format prompt with email data
    prompt = CLASSIFICATION_PROMPT.format(
        sender=email.original.sender,
        subject=email.original.subject,
        body=email.cleaned_body[:1000]  # Limit body to 1000 chars to save tokens
    )

    # Generate classification
    try:
        response = llm.generate(prompt)
        label = response.strip().upper()

        # Validate label
        valid_labels = {"ACTION", "DEADLINE", "TRANSACTION", "FYI", "IGNORE"}
        if label not in valid_labels:
            label = "FYI"  # Safe fallback
            confidence = 0.5
            reasoning = f"AI returned invalid label, defaulting to FYI. Original response: {response[:50]}"
        else:
            confidence = 0.7  # AI classifications are less certain than rules
            reasoning = "AI-based classification"

        return ClassificationResult(
            email_id=email.original.id,
            category=label,
            subject=email.subject,
            confidence=confidence,
            classifier_type="ai"
        )

    except Exception as e:
        # Fallback if LLM fails
        return ClassificationResult(
            email_id=email.original.id,
            category="FYI",
            subject=email.subject,
            confidence=0.3,
            classifier_type="ai"
        )


def classify_email(email: CleanedEmail) -> ClassificationResult:
    """
    Main classification function.
    Tries rule-based classification first, falls back to AI if no rule matches.

    Pipeline:
        1. Try rule-based classification (fast, deterministic)
        2. If no rule matches, use AI classification (slower, flexible)

    Args:
        email: CleanedEmail object

    Returns:
        ClassificationResult with category and confidence

    Example:
        >>> from core.models import EmailMessage
        >>> from processing.cleaning import clean_email
        >>>
        >>> email = EmailMessage(
        ...     id="123",
        ...     subject="Job Application",
        ...     sender="hr@company.com",
        ...     recipients=["me@example.com"],
        ...     body="Please review your application"
        ... )
        >>> cleaned = clean_email(email)
        >>> result = classify_email(cleaned)
        >>> print(result.category)
        "ACTION"
    """
    # Try rule-based first (fast path)
    rule_result = rule_based_classify(email)
    if rule_result:
        return rule_result

    # Fallback to AI (slow path)
    ai_result = ai_classify(email)
    return ai_result