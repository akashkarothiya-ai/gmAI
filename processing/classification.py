"""
Email classification system with rule-based and AI-based classifiers.

This module provides a hybrid classification approach:
1. Rule-based classification (fast, deterministic, high confidence)
2. AI-based classification (flexible, handles edge cases, lower confidence)

The system uses confidence thresholds to ensure only high-confidence
classifications are used, falling back to safer defaults when uncertain.
"""

from typing import Literal, Optional
from datetime import datetime

from core.models import CleanedEmail, ClassificationResult
from core.config import get_settings
from llm.factory import get_llm_provider
from llm.prompt import CLASSIFICATION_PROMPT
from processing.rules import RuleEngine, RuleMatch

# Classification categories
CategoryType = Literal["ACTION", "DEADLINE", "TRANSACTION", "FYI", "IGNORE"]

def _get_confidence_thresholds() -> dict[str, float]:
    """
    Get confidence thresholds from configuration.
    
    Returns:
        Dictionary mapping category to minimum confidence threshold
    """
    settings = get_settings()
    return {
        "ACTION": settings.min_confidence_action,
        "DEADLINE": settings.min_confidence_deadline,
        "TRANSACTION": settings.min_confidence_transaction,
        "IGNORE": settings.min_confidence_ignore,
        "FYI": settings.min_confidence_fyi
    }


# Global rule engine instance (initialized on first use)
_rule_engine: Optional[RuleEngine] = None


def _get_rule_engine() -> RuleEngine:
    """Get or create the global rule engine instance."""
    global _rule_engine
    if _rule_engine is None:
        _rule_engine = RuleEngine()
    return _rule_engine


def rule_based_classify(email: CleanedEmail) -> Optional[ClassificationResult]:
    """
    Classify email using the enhanced rule-based engine.
    
    Uses comprehensive pattern matching across multiple signals (subject, body, sender)
    and calculates confidence based on match strength.
    
    Args:
        email: CleanedEmail object
        
    Returns:
        ClassificationResult if rule matches, None if no rule applies
    """
    engine = _get_rule_engine()
    match = engine.match(email)
    
    if not match:
        return None
    
    # Apply confidence threshold
    thresholds = _get_confidence_thresholds()
    threshold = thresholds.get(match.category, 0.5)
    if match.confidence < threshold:
        # Downgrade to FYI if confidence is too low
        return ClassificationResult(
            email_id=email.original.id,
            category="FYI",
            subject=email.original.subject,
            confidence=match.confidence,
            classifier_type="rule_based"
        )
    
    return ClassificationResult(
        email_id=email.original.id,
        category=match.category,
        subject=email.original.subject,
        confidence=match.confidence,
        classifier_type="rule_based"
    )


def ai_classify(email: CleanedEmail) -> ClassificationResult:
    """
    Classify email using LLM (AI-based classification).
    
    Used as fallback when rule-based classification doesn't match.
    Implements enhanced prompting with examples and structured output parsing.
    
    Args:
        email: CleanedEmail object
        
    Returns:
        ClassificationResult with AI-generated label and confidence
    """
    llm = get_llm_provider()
    
    # Format prompt with email data
    prompt = CLASSIFICATION_PROMPT.format(
        sender=email.original.sender,
        subject=email.original.subject,
        body=email.cleaned_body[:1000]  # Limit body to save tokens
    )
    
    try:
        response = llm.generate(prompt)
        label, confidence = _parse_llm_response(response)
        
        # Validate and apply threshold
        valid_labels = {"ACTION", "DEADLINE", "TRANSACTION", "FYI", "IGNORE"}
        if label not in valid_labels:
            label = "FYI"
            confidence = 0.5
        
        # Apply confidence threshold
        thresholds = _get_confidence_thresholds()
        threshold = thresholds.get(label, 0.5)
        if confidence < threshold:
            label = "FYI"
            confidence = max(confidence, 0.5)
        
        return ClassificationResult(
            email_id=email.original.id,
            category=label,
            subject=email.original.subject,
            confidence=confidence,
            classifier_type="ai"
        )
    
    except Exception as e:
        # Fallback if LLM fails - always return FYI with low confidence
        return ClassificationResult(
            email_id=email.original.id,
            category="FYI",
            subject=email.original.subject,
            confidence=0.3,
            classifier_type="ai"
        )


def _parse_llm_response(response: str) -> tuple[str, float]:
    """
    Parse LLM response to extract category and confidence.
    
    Handles various response formats:
    - Simple: "ACTION"
    - With confidence: "ACTION:0.8"
    - With explanation: "ACTION (high confidence)"
    
    Args:
        response: Raw LLM response string
        
    Returns:
        Tuple of (category, confidence)
    """
    response = response.strip().upper()
    
    # Extract category (first word)
    words = response.split()
    if not words:
        return "FYI", 0.5
    
    category = words[0]
    
    # Try to extract confidence from response
    confidence = 0.7  # Default for AI classifications
    
    # Look for numeric confidence values
    import re
    confidence_match = re.search(r'(\d+\.?\d*)', response)
    if confidence_match:
        try:
            conf_value = float(confidence_match.group(1))
            # Normalize if > 1 (assume percentage)
            if conf_value > 1:
                conf_value = conf_value / 100
            confidence = min(max(conf_value, 0.0), 1.0)
        except ValueError:
            pass
    
    # Adjust confidence based on response quality indicators
    if any(word in response for word in ["HIGH", "CERTAIN", "SURE", "DEFINITE"]):
        confidence = min(confidence + 0.1, 0.9)
    elif any(word in response for word in ["LOW", "UNCERTAIN", "MAYBE", "POSSIBLE"]):
        confidence = max(confidence - 0.1, 0.4)
    
    return category, round(confidence, 2)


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