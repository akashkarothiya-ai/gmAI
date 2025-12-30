from mail.client import GmailClient
from processing.cleaning import clean_email
from processing.classification import classify_email
from processing.generate import group_by_category, build_briefing
from core.config import get_settings

def run():
    """Process inbox and send daily briefing."""

    settings = get_settings()

    print("Starting gmAI Email Processor\n")

    # Initialize Gmail client
    client = GmailClient()

    try:
        # Connect to Gmail
        print("Connecting to Gmail...")
        client.connect()

        # Read emails
        print(f"Fetching emails from last {settings.days_to_fetch} day(s)...")
        emails = client.read_emails()

        if not emails:
            print("No new emails to process")
            return

        print(f"\n Processing {len(emails)} emails...\n")

        # Process each email
        results = []
        for i, email in enumerate(emails, 1):
            try:
                # Clean
                cleaned = clean_email(email)

                # Classify
                result = classify_email(cleaned)
                results.append(result)

                print(f"  [{i}/{len(emails)}] {result.category:12} | {email.subject}")

            except Exception as e:
                print(f"Error processing email {email.id}: {str(e)}")
                continue

        # Group by category
        grouped = group_by_category(results)

        # Build briefing
        print("\n Building briefing...")
        briefing_body = build_briefing(grouped, user_name="Akash")

        # Send briefing email
        print("Sending briefing email...")
        client.send_email(
            to=settings.gmail_email,
            subject="Your Daily Email Briefing",
            body=briefing_body
        )

        print("\n Processing complete!")
        print(f"Summary: {len(results)} emails classified")
        for category, items in grouped.items():
            print(f"   - {category}: {len(items)}")

    except Exception as e:
        print(f"\n Error: {str(e)}")
        raise

    finally:
        # Always disconnect
        client.disconnect()


if __name__ == "__main__":
    run()