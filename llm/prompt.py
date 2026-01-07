"""
Prompt templates for LLM-based classification.

This module provides structured prompts with examples to guide
the LLM toward accurate and consistent classifications.
"""

CLASSIFICATION_PROMPT = """You are an email classification assistant. Your task is to classify emails into exactly ONE category based on their content and intent.

CATEGORIES:
1. ACTION: Requires immediate action or response from the recipient
   - Job applications, interview requests, meeting RSVPs
   - Security alerts, account verification requests
   - Approval requests, review requests, tasks assigned
   - Any email that explicitly asks for a response or action

2. DEADLINE: Contains time-sensitive information with specific deadlines
   - Bills with due dates, payment deadlines
   - Application deadlines, submission deadlines
   - Expiration notices, renewal deadlines
   - Any email with a specific date by which something must be done

3. TRANSACTION: Financial or commercial transaction notifications
   - Receipts, invoices, payment confirmations
   - Bank statements, transaction alerts
   - Shipping notifications, delivery confirmations
   - Subscription renewals, billing statements

4. FYI: Informational content, no action required
   - Newsletters, updates, announcements
   - Educational content, informational articles
   - Status updates, confirmations (non-transactional)
   - General information sharing

5. IGNORE: Low-value or promotional content
   - Spam, marketing emails, promotional offers
   - Social media notifications (non-actionable)
   - Automated system messages (non-critical)
   - Content that can be safely ignored

CLASSIFICATION RULES:
- Money movement indicators (debited, credited, UPI, Rs., INR, transaction ID, card ending) → TRANSACTION
- Explicit action requests ("please respond", "action required", "your approval needed") → ACTION
- Date-specific deadlines ("due by", "expires on", "deadline") → DEADLINE
- Promotional language ("limited time", "act now", "special offer") → IGNORE
- Newsletters and digests → IGNORE or FYI (depending on value)
- TRANSACTION takes priority over FYI when both indicators present
- DEADLINE takes priority over ACTION when both present with dates

EXAMPLES:

Example 1:
From: noreply@bank.com
Subject: Transaction Alert - Payment Received
Body: Your account has been credited with Rs. 5000. Transaction ID: TXN123456
Category: TRANSACTION

Example 2:
From: hr@company.com
Subject: Interview Scheduled - Please Confirm
Body: We would like to schedule an interview. Please respond with your availability.
Category: ACTION

Example 3:
From: billing@utility.com
Subject: Monthly Bill - Due Date: Jan 15, 2025
Body: Your monthly bill of Rs. 2000 is due by January 15, 2025.
Category: DEADLINE

Example 4:
From: newsletter@tech.com
Subject: Weekly Tech Digest
Body: This week's top stories in technology...
Category: IGNORE

Example 5:
From: security@account.com
Subject: Security Alert - New Login Detected
Body: We detected a login from a new device. Please verify if this was you.
Category: ACTION

EMAIL TO CLASSIFY:
From: {sender}
Subject: {subject}
Body: {body}

INSTRUCTIONS:
1. Analyze the email content carefully
2. Apply the classification rules
3. Consider the examples above
4. Respond with ONLY the category name (one word: ACTION, DEADLINE, TRANSACTION, FYI, or IGNORE)
5. Do not include explanations, just the category name

Category:"""