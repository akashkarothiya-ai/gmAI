"""Gmail client for reading and sending emails."""

import imaplib
import smtplib
import email
from email.mime.text import MIMEText
from typing import List
from datetime import datetime, timedelta

from core.config import get_settings
from core.models import EmailMessage


class GmailClient:
    """
    Gmail client using IMAP for reading and SMTP for sending.
    Handles authentication, connection management, and error handling.
    """

    def __init__(self):
        """Initialize Gmail client with settings from config."""
        self.settings = get_settings()
        self.imap_connection = None
        self.imap_server = self.settings.gmail_imap_server
        self.imap_port = self.settings.gmail_imap_port
        self.email = self.settings.gmail_email
        self.password = self.settings.gmail_password.get_secret_value()

    def connect(self) -> None:
        """
        Connect to Gmail IMAP server and authenticate.

        Raises:
            ConnectionError: If connection fails
            AuthenticationError: If login fails
        """
        try:
            self.imap_connection = imaplib.IMAP4_SSL(
                self.imap_server,
                self.imap_port
            )
            self.imap_connection.login(self.email, self.password)
            print(f"Connected to {self.email}")
        except imaplib.IMAP4.error as e:
            raise ConnectionError(f"Failed to connect to Gmail: {str(e)}")
        except Exception as e:
            raise Exception(f"Unexpected error during connection: {str(e)}")

    def disconnect(self) -> None:
        """Disconnect from IMAP server."""
        if self.imap_connection:
            try:
                self.imap_connection.logout()
                print("Disconnected from Gmail")
            except Exception as e:
                print(f"Error during disconnect: {str(e)}")

    def read_emails(
            self,
            folder: str = "inbox",
            days: int = None
    ) -> List[EmailMessage]:
        """
        Read emails from Gmail folder.

        Args:
            folder: Gmail folder to read from (default: "inbox")
            days: Number of days to look back (default: from config)

        Returns:
            List of EmailMessage objects

        Raises:
            ConnectionError: If not connected to IMAP
        """
        if not self.imap_connection:
            raise ConnectionError("Not connected to Gmail. Call connect() first.")

        days = days or self.settings.days_to_fetch

        try:
            # Select folder
            self.imap_connection.select(folder)

            # Search for emails since N days ago
            since_date = (datetime.now() - timedelta(days=days)).strftime("%d-%b-%Y")
            status, messages = self.imap_connection.search(
                None,
                f'(SINCE {since_date})'
            )

            if status != "OK":
                raise Exception(f"Search failed: {status}")

            email_ids = messages[0].split()
            print(f"Found {len(email_ids)} emails")

            # Limit emails based on config
            max_emails = self.settings.max_emails_to_fetch
            if len(email_ids) > max_emails:
                email_ids = email_ids[-max_emails:]  # Get most recent emails
                print(f"Limiting to {max_emails} most recent emails")

            # Fetch emails
            emails = []
            for email_id in email_ids:
                try:
                    email_msg = self._fetch_email(email_id)
                    if email_msg:
                        emails.append(email_msg)
                except Exception as e:
                    # Safe error printing with encoding handling
                    try:
                        print(f"Error fetching email {email_id}: {str(e)}")
                    except UnicodeEncodeError:
                        error_msg = str(e).encode('ascii', 'replace').decode('ascii')
                        print(f"Error fetching email {email_id}: {error_msg}")
                    continue

            return emails

        except Exception as e:
            raise Exception(f"Failed to read emails: {str(e)}")

    def _fetch_email(self, email_id: bytes) -> EmailMessage:
        """
        Fetch and parse a single email.

        Args:
            email_id: IMAP email ID

        Returns:
            EmailMessage object
        """
        _, msg_data = self.imap_connection.fetch(email_id, "(RFC822)")
        raw_email = email.message_from_bytes(msg_data[0][1])

        # Decode headers
        subject = self._decode_header(raw_email.get("subject", ""))
        sender = self._decode_header(raw_email.get("from", ""))
        to = self._decode_header(raw_email.get("to", ""))

        # Extract recipients (handle multiple)
        recipients = [addr.strip() for addr in to.split(",") if addr.strip()]

        # Extract body
        body = self._extract_body(raw_email)

        # Create EmailMessage object
        return EmailMessage(
            id=email_id.decode(),
            subject=subject,
            sender=sender,
            recipients=recipients,
            body=body
        )

    def _decode_header(self, header: str) -> str:
        """Decode MIME-encoded email header with proper Unicode handling."""
        if not header:
            return ""

        decoded_parts = email.header.decode_header(header)
        decoded_str = ""

        for part, encoding in decoded_parts:
            if isinstance(part, bytes):
                try:
                    # Try specified encoding first
                    if encoding:
                        decoded_str += part.decode(encoding, errors="replace")
                    else:
                        # Try UTF-8, then fallback
                        decoded_str += part.decode("utf-8", errors="replace")
                except (LookupError, AttributeError, UnicodeDecodeError):
                    # Fallback chain: utf-8 -> latin-1
                    try:
                        decoded_str += part.decode("utf-8", errors="replace")
                    except UnicodeDecodeError:
                        decoded_str += part.decode("latin-1", errors="replace")
            else:
                decoded_str += part

        return decoded_str

    def _extract_body(self, msg: email.message.Message) -> str:
        """Extract body from email message."""
        body = ""

        if msg.is_multipart():
            for part in msg.walk():
                content_type = part.get_content_type()
                if content_type == "text/plain":
                    payload = part.get_payload(decode=True)
                    charset = part.get_content_charset() or "utf-8"
                    body = self._safe_decode(payload, charset)
                    break
                elif content_type == "text/html" and not body:
                    # Fallback to HTML if no plain text
                    payload = part.get_payload(decode=True)
                    charset = part.get_content_charset() or "utf-8"
                    body = self._safe_decode(payload, charset)
        else:
            payload = msg.get_payload(decode=True)
            charset = msg.get_content_charset() or "utf-8"
            body = self._safe_decode(payload, charset)

        return body

    def _safe_decode(self, payload: bytes, charset: str) -> str:
        """Safely decode email payload with proper Unicode handling."""
        if not payload:
            return ""

        # Try the specified charset first
        try:
            if charset:
                return payload.decode(charset, errors="replace")
        except (UnicodeDecodeError, LookupError, AttributeError):
            pass

        # Fallback to UTF-8
        try:
            return payload.decode("utf-8", errors="replace")
        except (UnicodeDecodeError, LookupError):
            # Last resort: decode with latin-1 (never fails)
            return payload.decode("latin-1", errors="replace")

    def send_email(
            self,
            to: str,
            subject: str,
            body: str
    ) -> None:
        """
        Send email via Gmail SMTP.

        Args:
            to: Recipient email address
            subject: Email subject
            body: Email body (plain text)

        Raises:
            Exception: If sending fails
        """
        try:
            # Ensure UTF-8 encoding for email body
            msg = MIMEText(body, _charset="utf-8")
            msg["Subject"] = subject
            msg["From"] = self.email
            msg["To"] = to

            with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
                server.login(self.email, self.password)
                server.send_message(msg)

            print(f"Email sent to {to}")

        except Exception as e:
            raise Exception(f"Failed to send email: {str(e)}")