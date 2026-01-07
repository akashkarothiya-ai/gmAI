from typing import List, Dict, Optional
from pydantic import BaseModel, Field, EmailStr, field_validator


class EmailMessage(BaseModel):
    """
    Represents a raw email message from the mail server.
    """
    id: str
    subject: str
    sender: str
    recipients: List[str]
    body: str

    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "id": "msg_123",
                "subject": "Meeting Tomorrow",
                "sender": "alice@example.com",
                "recipients": ["bob@example.com"],
                "body": "Let's meet at 10am",
            }
        }


class CleanedEmail(BaseModel):
    """
    Represents an email after cleaning/preprocessing.

    """
    original: EmailMessage
    cleaned_body: str
    subject: str
    extracted_links: List[str]


class ClassificationResult(BaseModel):
    """
    Result of email classification.
    """
    email_id: str
    category: str
    subject: str
    confidence: float = Field(ge=0.0, le=1.0)
    classifier_type: str
    
    # Feature 2: Enhanced briefing fields
    extracted_date: Optional[str] = None  # Extracted deadline date (ISO format)
    action_summary: Optional[str] = None  # Extracted action summary
    urgency_score: float = 0.0  # Calculated urgency score (0.0 to 1.0)

    @field_validator('classifier_type')
    @classmethod
    def validate_classifier_type(cls, value: str) -> str:
        """Ensure classifier_type is either 'rule_based' or 'ai'"""
        allowed_types = {'rule_based', 'ai'}
        if value not in allowed_types:
            raise ValueError(
                f"classifier_type must be one of {allowed_types}, got '{value}'"
            )
        return value