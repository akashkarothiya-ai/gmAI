"""Email cleaning utilities for preprocessing raw email content."""

import re
import html
from typing import List, Tuple
from email.header import decode_header

from bs4 import BeautifulSoup

from core.models import EmailMessage, CleanedEmail


def decode_mime(text: str) -> str:
    """
    Decode MIME-encoded header text.

    Args:
        text: MIME-encoded text (e.g., email subject or body)

    Returns:
        Decoded UTF-8 string

    Example:
        >>> decode_mime("=?UTF-8?B?SGVsbG8gV29ybGQ=?=")
        "Hello World"
    """
    if not text:
        return ""

    parts = decode_header(text)
    decoded = ""

    for part, encoding in parts:
        if isinstance(part, bytes):
            try:
                decoded += part.decode(encoding or "utf-8", errors="ignore")
            except (LookupError, AttributeError):
                # Fallback if encoding is invalid
                decoded += part.decode("utf-8", errors="ignore")
        else:
            decoded += part

    return decoded


def strip_html(text: str) -> str:
    """
    Remove HTML tags and convert entities to text using BeautifulSoup.

    Args:
        text: HTML content

    Returns:
        Plain text without HTML tags

    Example:
        >>> strip_html("<p>Hello <b>World</b></p>")
        "Hello World"
    """
    if not text or "<" not in text:
        return text

    # Parse HTML with BeautifulSoup
    soup = BeautifulSoup(text, "html.parser")

    # Remove script, style, and other non-content tags
    for tag in soup(["script", "style", "head", "meta", "link", "noscript"]):
        tag.decompose()

    # Extract text with newline separators
    text = soup.get_text(separator="\n")

    # Convert HTML entities
    text = html.unescape(text)

    return text


def extract_and_remove_links(text: str) -> Tuple[str, List[str]]:
    """
    Extract URLs from text and remove them.

    Args:
        text: Text potentially containing URLs

    Returns:
        Tuple of (cleaned_text, list_of_urls)

    Example:
        >>> extract_and_remove_links("Check https://example.com now")
        ("Check  now", ["https://example.com"])
    """
    if not text:
        return text, []

    # Comprehensive URL pattern
    url_pattern = r'https?://[^\s<>"{}|\\^`\[\]]+'

    # Extract all URLs
    urls = re.findall(url_pattern, text)

    # Remove URLs from text
    cleaned_text = re.sub(url_pattern, '', text)

    return cleaned_text, urls


def semantic_trim(text: str, max_lines: int = 50) -> str:
    """
    Trim text to a reasonable number of lines.
    Removes empty lines and limits output.

    Args:
        text: Input text
        max_lines: Maximum number of lines to keep

    Returns:
        Trimmed text
    """
    if not text:
        return ""

    lines = [line.strip() for line in text.split("\n") if line.strip()]
    return "\n".join(lines[:max_lines])


def clean_email(email: EmailMessage) -> CleanedEmail:
    """
    Main cleaning pipeline for email preprocessing.

    Pipeline steps:
        1. Get email body
        2. Strip HTML if present
        3. Normalize line breaks
        4. Extract and remove links
        5. Semantic trimming
        6. Final cleanup

    Args:
        email: Raw EmailMessage object

    Returns:
        CleanedEmail object with cleaned content and extracted metadata

    Example:
        >>> email = EmailMessage(
        ...     id="123",
        ...     subject="Test",
        ...     sender="test@example.com",
        ...     recipients=["user@example.com"],
        ...     body="<p>Check https://example.com</p>"
        ... )
        >>> cleaned = clean_email(email)
        >>> print(cleaned.cleaned_body)
        "Check"
        >>> print(cleaned.extracted_links)
        ["https://example.com"]
    """
    body = email.body

    if not body:
        return CleanedEmail(
            original=email,
            cleaned_body="",
            subject=email.subject,
            extracted_links=[]
        )

    # Step 1: Strip HTML if present
    if "<html" in body.lower() or "<div" in body.lower() or "<p>" in body.lower():
        body = strip_html(body)

    # Step 2: Normalize line breaks
    body = body.replace("\r\n", "\n").replace("\r", "\n")

    # Step 3: Extract and remove links
    body, extracted_links = extract_and_remove_links(body)

    # Step 4: Semantic trim
    body = semantic_trim(body, max_lines=50)

    # Step 5: Final cleanup - remove extra whitespace
    body = re.sub(r'\n{3,}', '\n\n', body)  # Max 2 consecutive newlines
    body = body.strip()

    return CleanedEmail(
        original=email,
        cleaned_body=body,
        subject=email.subject,
        extracted_links=extracted_links
    )