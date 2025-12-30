"""Prompt templates for LLM-based classification."""

CLASSIFICATION_PROMPT = """You are an email classification assistant. Classify the following email into exactly ONE category.

Categories:
- ACTION: Requires immediate action or response (job applications, meeting requests, tasks)
- DEADLINE: Contains time-sensitive information with deadlines
- TRANSACTION: Receipts, invoices, confirmations, shipping notifications
- FYI: Informational, no action needed (newsletters, updates, announcements)
- IGNORE: Spam, promotional, unimportant (social media notifications, marketing)

RULES:

- If the email mentions money movement (debited, credited, UPI, Rs., INR, txn, card, bank alert) → TRANSACTION
- TRANSACTION always overrides FYI
- Choose DEADLINE over ACTION if a date exists
- IGNORE promotions and newsletters
- Respond with ONLY ONE WORD from the category list
- NO explanation

Email Details:
From: {sender}
Subject: {subject}
Body: {body}

Respond with ONLY the category name (ACTION, DEADLINE, TRANSACTION, FYI, or IGNORE).
Category:"""