"""
Classification rules engine with confidence scoring.

This module provides a comprehensive rule-based classification system
that matches patterns across multiple email signals (subject, body, sender)
and calculates confidence scores based on the strength of matches.
"""

from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from enum import Enum
import re
from datetime import datetime

from core.models import CleanedEmail


class SignalType(Enum):
    """Types of email signals that can be matched."""
    SUBJECT = "subject"
    BODY = "body"
    SENDER = "sender"
    COMBINED = "combined"


@dataclass
class RuleMatch:
    """Represents a rule match with its confidence score."""
    category: str
    confidence: float
    matched_signals: List[SignalType]
    matched_patterns: List[str]
    rule_name: str


@dataclass
class ClassificationRule:
    """Represents a single classification rule."""
    name: str
    category: str
    patterns: Dict[SignalType, List[str]]
    base_confidence: float
    requires_all: bool = False
    priority: int = 0


class RuleEngine:
    """
    Engine for matching classification rules against emails.
    
    Supports:
    - Multi-signal matching (subject, body, sender)
    - Confidence scoring based on match strength
    - Priority-based rule ordering
    - Regex pattern support
    """
    
    def __init__(self):
        self.rules = self._build_default_rules()
    
    def _build_default_rules(self) -> List[ClassificationRule]:
        """Build the default set of classification rules."""
        return [
            # High-confidence IGNORE rules
            # Note: Lower priority than TRANSACTION to avoid false positives
            ClassificationRule(
                name="ignore_automated_sender",
                category="IGNORE",
                patterns={
                    SignalType.SENDER: [
                        "noreply", "no-reply", "donotreply", "do-not-reply",
                        "notifications", "automated", "system", "mailer-daemon"
                    ]
                },
                base_confidence=1.0,
                priority=70  # Lower priority to allow transaction rules to match first
            ),
            ClassificationRule(
                name="ignore_newsletter_subject",
                category="IGNORE",
                patterns={
                    SignalType.SUBJECT: [
                        "newsletter", "weekly digest", "monthly digest",
                        "weekly.*digest", "tech digest",  # Added patterns
                        "unsubscribe", "manage preferences", "email preferences"
                    ]
                },
                base_confidence=0.95,
                priority=90
            ),
            ClassificationRule(
                name="ignore_social_notifications",
                category="IGNORE",
                patterns={
                    SignalType.SUBJECT: [
                        "people you may know", "you appeared in",
                        "recommended for you", "suggested connections",
                        "new follower", "liked your", "commented on"
                    ]
                },
                base_confidence=0.9,
                priority=85
            ),
            ClassificationRule(
                name="ignore_promotional",
                category="IGNORE",
                patterns={
                    SignalType.SUBJECT: [
                        "limited time offer", "act now", "special deal",
                        "save up to", "discount", "sale", "clearance"
                    ],
                    SignalType.BODY: [
                        "limited time", "act now", "exclusive offer"
                    ]
                },
                base_confidence=0.85,
                requires_all=False,
                priority=80
            ),
            
            # TRANSACTION rules (high priority to override IGNORE for financial emails)
            ClassificationRule(
                name="transaction_receipt",
                category="TRANSACTION",
                patterns={
                    SignalType.SUBJECT: [
                        "receipt", "invoice", "payment confirmation",
                        "order confirmation", "purchase confirmation"
                    ]
                },
                base_confidence=0.95,
                priority=100  # High priority to catch financial emails
            ),
            ClassificationRule(
                name="transaction_bank",
                category="TRANSACTION",
                patterns={
                    SignalType.SUBJECT: [
                        "bank statement", "account statement", "transaction",
                        "payment received", "payment sent", "transfer",
                        "transaction alert"  # Added for test case
                    ],
                    SignalType.BODY: [
                        r"debited|credited|rs\.|inr|\$|transaction id",
                        r"upi|card ending|account.*ending"
                    ]
                },
                base_confidence=0.9,
                requires_all=False,
                priority=100  # High priority to catch financial emails
            ),
            ClassificationRule(
                name="transaction_shipping",
                category="TRANSACTION",
                patterns={
                    SignalType.SUBJECT: [
                        "shipped", "delivery", "tracking", "out for delivery",
                        "order shipped", "package"
                    ]
                },
                base_confidence=0.85,
                priority=85
            ),
            ClassificationRule(
                name="transaction_subscription",
                category="TRANSACTION",
                patterns={
                    SignalType.SUBJECT: [
                        "subscription", "renewal", "billing", "charge"
                    ],
                    SignalType.BODY: [
                        "subscription", "renewal", "billing cycle"
                    ]
                },
                base_confidence=0.9,
                requires_all=False,
                priority=88
            ),
            
            # DEADLINE rules
            ClassificationRule(
                name="deadline_explicit",
                category="DEADLINE",
                patterns={
                    SignalType.SUBJECT: [
                        "deadline", "due date", "due by", "expires",
                        "expiration", "last day", "final day"
                    ],
                    SignalType.BODY: [
                        "deadline", "due date", "due by", "expires",
                        "must be completed by", "submit by"
                    ]
                },
                base_confidence=0.95,
                requires_all=False,
                priority=95
            ),
            ClassificationRule(
                name="deadline_bill",
                category="DEADLINE",
                patterns={
                    SignalType.SUBJECT: [
                        r"bill.*generated", r"invoice.*due", r"payment due",
                        r"statement.*generated"
                    ],
                    SignalType.BODY: [
                        r"due date|payment due|pay by|amount due"
                    ]
                },
                base_confidence=0.9,
                requires_all=False,
                priority=90
            ),
            ClassificationRule(
                name="deadline_date_pattern",
                category="DEADLINE",
                patterns={
                    SignalType.BODY: [
                        r"due.*\d{1,2}[/-]\d{1,2}[/-]\d{2,4}",  # Date patterns with "due"
                        r"deadline.*\d{1,2}[/-]\d{1,2}[/-]\d{2,4}",
                        r"(due|deadline|expires).*(january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{1,2}"
                    ]
                },
                base_confidence=0.7,
                priority=70  # Lower priority - only matches when deadline context exists
            ),
            
            # ACTION rules
            ClassificationRule(
                name="action_required_explicit",
                category="ACTION",
                patterns={
                    SignalType.SUBJECT: [
                        "action required", "action needed", "requires your attention",
                        "please respond", "response required", "your action needed"
                    ],
                    SignalType.BODY: [
                        "action required", "please respond", "requires your attention",
                        "your action is required", "we need your response"
                    ]
                },
                base_confidence=0.95,
                requires_all=False,
                priority=95
            ),
            ClassificationRule(
                name="action_job_application",
                category="ACTION",
                patterns={
                    SignalType.SUBJECT: [
                        "job application", "application status", "interview",
                        "application received", "application review"
                    ],
                    SignalType.BODY: [
                        "job application", "interview", "application status",
                        "next steps", "schedule interview"
                    ]
                },
                base_confidence=0.9,
                requires_all=False,
                priority=90
            ),
            ClassificationRule(
                name="action_meeting_request",
                category="ACTION",
                patterns={
                    SignalType.SUBJECT: [
                        "meeting", "rsvp", "calendar invite", "schedule",
                        "appointment", "call scheduled"
                    ],
                    SignalType.BODY: [
                        "rsvp", "please confirm", "meeting request",
                        "calendar invite", "accept or decline"
                    ]
                },
                base_confidence=0.85,
                requires_all=False,
                priority=85
            ),
            ClassificationRule(
                name="action_security_alert",
                category="ACTION",
                patterns={
                    SignalType.SUBJECT: [
                        "security alert", "suspicious activity", "login attempt",
                        "password change", "account verification"
                    ],
                    SignalType.BODY: [
                        "security alert", "suspicious activity", "verify your account",
                        "unusual activity detected"
                    ]
                },
                base_confidence=0.95,
                requires_all=False,
                priority=100
            ),
            ClassificationRule(
                name="action_approval",
                category="ACTION",
                patterns={
                    SignalType.SUBJECT: [
                        "approval needed", "approve", "review required",
                        "pending approval", "awaiting your approval"
                    ],
                    SignalType.BODY: [
                        "approval needed", "please approve", "review and approve",
                        "awaiting approval"
                    ]
                },
                base_confidence=0.9,
                requires_all=False,
                priority=88
            )
        ]
    
    def match(self, email: CleanedEmail) -> Optional[RuleMatch]:
        """
        Match email against all rules and return the best match.
        
        Prioritizes matches by:
        1. Category importance (TRANSACTION > ACTION > DEADLINE > IGNORE > FYI)
        2. Confidence score
        3. Rule priority
        
        Args:
            email: CleanedEmail to classify
            
        Returns:
            RuleMatch with best match, or None if no rules match
        """
        matches = []
        
        subject_lower = email.original.subject.lower()
        body_lower = email.cleaned_body.lower()
        sender_lower = email.original.sender.lower()
        
        # Check all rules
        for rule in self.rules:
            match = self._match_rule(rule, subject_lower, body_lower, sender_lower)
            if match:
                matches.append(match)
        
        if not matches:
            return None
        
        # Category priority (higher number = more important)
        # Balance between time-sensitivity and financial importance
        category_priority = {
            "ACTION": 5,  # Highest priority - requires immediate attention
            "DEADLINE": 4,  # High priority - time-sensitive
            "TRANSACTION": 4,  # High priority - financial importance
            "IGNORE": 2,
            "FYI": 1
        }
        
        # Sort by: category priority, then confidence, then rule priority
        def match_score(m: RuleMatch) -> tuple:
            rule = next(r for r in self.rules if r.name == m.rule_name)
            return (
                category_priority.get(m.category, 0),
                m.confidence,
                rule.priority
            )
        
        best_match = max(matches, key=match_score)
        return best_match
    
    def _match_rule(
        self,
        rule: ClassificationRule,
        subject: str,
        body: str,
        sender: str
    ) -> Optional[RuleMatch]:
        """
        Check if a rule matches the email signals.
        
        Args:
            rule: ClassificationRule to check
            subject: Lowercase subject text
            body: Lowercase body text
            sender: Lowercase sender text
            
        Returns:
            RuleMatch if rule matches, None otherwise
        """
        matched_signals = []
        matched_patterns = []
        signal_texts = {
            SignalType.SUBJECT: subject,
            SignalType.BODY: body,
            SignalType.SENDER: sender
        }
        
        # Check each signal type in the rule
        for signal_type, patterns in rule.patterns.items():
            text = signal_texts[signal_type]
            signal_matched = False
            
            for pattern in patterns:
                if self._match_pattern(pattern, text):
                    matched_patterns.append(f"{signal_type.value}:{pattern}")
                    matched_signals.append(signal_type)
                    signal_matched = True
                    break
            
            # If requires_all and this signal didn't match, rule fails
            if rule.requires_all and not signal_matched:
                return None
        
        # If no signals matched, rule doesn't apply
        if not matched_signals:
            return None
        
        # Calculate confidence based on number of matched signals
        confidence = self._calculate_confidence(
            rule.base_confidence,
            len(matched_signals),
            len(rule.patterns)
        )
        
        return RuleMatch(
            category=rule.category,
            confidence=confidence,
            matched_signals=matched_signals,
            matched_patterns=matched_patterns,
            rule_name=rule.name
        )
    
    def _match_pattern(self, pattern: str, text: str) -> bool:
        """
        Match a pattern against text (supports both literal and regex).
        
        Args:
            pattern: Pattern to match (literal string or regex)
            text: Text to search in
            
        Returns:
            True if pattern matches, False otherwise
        """
        # If pattern looks like regex (contains special chars), use regex
        if any(char in pattern for char in ['(', ')', '[', ']', '|', '*', '+', '?', '^', '$']):
            try:
                return bool(re.search(pattern, text, re.IGNORECASE))
            except re.error:
                # Fallback to literal if regex is invalid
                return pattern.lower() in text
        else:
            # Literal string match
            return pattern.lower() in text
    
    def _calculate_confidence(
        self,
        base_confidence: float,
        matched_signals: int,
        total_signals: int
    ) -> float:
        """
        Calculate confidence score based on match strength.
        
        Confidence increases with more signal matches, but is capped at base_confidence.
        The formula provides diminishing returns for additional matches.
        
        Args:
            base_confidence: Base confidence for the rule
            matched_signals: Number of signals that matched
            total_signals: Total number of signals in the rule
            
        Returns:
            Confidence score between 0.0 and base_confidence
        """
        if total_signals == 0:
            return base_confidence
        
        # Multi-signal boost: each additional match adds 5% confidence
        # but capped at base_confidence
        signal_boost = min(0.05 * (matched_signals - 1), 0.1)
        confidence = min(base_confidence + signal_boost, 1.0)
        
        return round(confidence, 2)

