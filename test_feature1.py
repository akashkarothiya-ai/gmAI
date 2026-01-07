"""
End-to-end test suite for Feature 1: Classification Confidence System.

This script tests:
1. Rule engine matching
2. Confidence scoring
3. Threshold enforcement
4. LLM integration
5. Full classification pipeline
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from core.models import EmailMessage, CleanedEmail
from processing.cleaning import clean_email
from processing.classification import classify_email, rule_based_classify
from processing.rules import RuleEngine


def test_rule_engine():
    """Test the rule engine with various email types."""
    print("=" * 60)
    print("TEST 1: Rule Engine Matching")
    print("=" * 60)
    
    engine = RuleEngine()
    
    test_cases = [
        {
            "name": "Transaction - Bank Statement",
            "email": EmailMessage(
                id="test1",
                subject="Bank Account Statement Dec-25",
                sender="noreply@bank.com",
                recipients=["user@example.com"],
                body="Your account statement for December 2025 has been generated."
            ),
            "expected_category": "TRANSACTION",
            "min_confidence": 0.85
        },
        {
            "name": "Action - Security Alert",
            "email": EmailMessage(
                id="test2",
                subject="Security Alert - New Login Detected",
                sender="security@account.com",
                recipients=["user@example.com"],
                body="We detected a login from a new device. Please verify if this was you."
            ),
            "expected_category": "ACTION",
            "min_confidence": 0.9
        },
        {
            "name": "Deadline - Bill Due",
            "email": EmailMessage(
                id="test3",
                subject="Monthly Maintenance Charges - JAN - 2025 generated for Block D-203",
                sender="billing@utility.com",
                recipients=["user@example.com"],
                body="Your bill of Rs. 2000 is due by January 15, 2025."
            ),
            "expected_category": "DEADLINE",
            "min_confidence": 0.85
        },
        {
            "name": "Ignore - Newsletter",
            "email": EmailMessage(
                id="test4",
                subject="Weekly Tech Digest",
                sender="newsletter@tech.com",
                recipients=["user@example.com"],
                body="This week's top stories in technology..."
            ),
            "expected_category": "IGNORE",
            "min_confidence": 0.85
        },
        {
            "name": "Action - Job Application",
            "email": EmailMessage(
                id="test5",
                subject="Great News! We've Received Your Application",
                sender="hr@company.com",
                recipients=["user@example.com"],
                body="We have received your job application. Next steps will be shared soon."
            ),
            "expected_category": "ACTION",
            "min_confidence": 0.8
        }
    ]
    
    passed = 0
    failed = 0
    
    for test_case in test_cases:
        print(f"\nTesting: {test_case['name']}")
        cleaned = clean_email(test_case['email'])
        match = engine.match(cleaned)
        
        if match:
            print(f"  Category: {match.category} (expected: {test_case['expected_category']})")
            print(f"  Confidence: {match.confidence} (min: {test_case['min_confidence']})")
            print(f"  Matched Signals: {[s.value for s in match.matched_signals]}")
            print(f"  Rule: {match.rule_name}")
            
            if (match.category == test_case['expected_category'] and 
                match.confidence >= test_case['min_confidence']):
                print("  Result: PASS")
                passed += 1
            else:
                print("  Result: FAIL")
                failed += 1
        else:
            print("  Result: FAIL - No match found")
            failed += 1
    
    print(f"\nRule Engine Tests: {passed} passed, {failed} failed")
    return failed == 0


def test_confidence_thresholds():
    """Test that confidence thresholds are enforced."""
    print("\n" + "=" * 60)
    print("TEST 2: Confidence Threshold Enforcement")
    print("=" * 60)
    
    # Create an email that should match but with low confidence
    email = EmailMessage(
        id="test_threshold",
        subject="Some ambiguous email",
        sender="unknown@sender.com",
        recipients=["user@example.com"],
        body="This email is ambiguous and should default to FYI if confidence is low."
    )
    
    cleaned = clean_email(email)
    result = classify_email(cleaned)
    
    print(f"\nEmail: {email.subject}")
    print(f"Category: {result.category}")
    print(f"Confidence: {result.confidence}")
    print(f"Classifier: {result.classifier_type}")
    
    # Should be FYI if confidence is below threshold
    if result.category == "FYI":
        print("Result: PASS - Low confidence correctly downgraded to FYI")
        return True
    else:
        print(f"Result: FAIL - Expected FYI, got {result.category}")
        return False


def test_full_pipeline():
    """Test the complete classification pipeline."""
    print("\n" + "=" * 60)
    print("TEST 3: Full Classification Pipeline")
    print("=" * 60)
    
    test_emails = [
        {
            "subject": "Transaction Alert - Payment Received",
            "sender": "noreply@bank.com",
            "body": "Your account has been credited with Rs. 5000. Transaction ID: TXN123456"
        },
        {
            "subject": "Interview Scheduled - Please Confirm",
            "sender": "hr@company.com",
            "body": "We would like to schedule an interview. Please respond with your availability."
        },
        {
            "subject": "Monthly Bill - Due Date: Jan 15, 2025",
            "sender": "billing@utility.com",
            "body": "Your monthly bill of Rs. 2000 is due by January 15, 2025."
        }
    ]
    
    passed = 0
    failed = 0
    
    for i, email_data in enumerate(test_emails, 1):
        print(f"\nTest Email {i}: {email_data['subject']}")
        email = EmailMessage(
            id=f"pipeline_test_{i}",
            subject=email_data['subject'],
            sender=email_data['sender'],
            recipients=["user@example.com"],
            body=email_data['body']
        )
        
        cleaned = clean_email(email)
        result = classify_email(cleaned)
        
        print(f"  Category: {result.category}")
        print(f"  Confidence: {result.confidence}")
        print(f"  Classifier: {result.classifier_type}")
        
        # Verify confidence is within valid range
        if 0.0 <= result.confidence <= 1.0:
            print("  Result: PASS")
            passed += 1
        else:
            print(f"  Result: FAIL - Invalid confidence: {result.confidence}")
            failed += 1
    
    print(f"\nPipeline Tests: {passed} passed, {failed} failed")
    return failed == 0


def test_rule_based_vs_ai():
    """Test that rule-based classification is preferred over AI."""
    print("\n" + "=" * 60)
    print("TEST 4: Rule-Based vs AI Classification")
    print("=" * 60)
    
    # Email that should match a rule
    email = EmailMessage(
        id="test_priority",
        subject="Bank Statement Dec-25",
        sender="noreply@bank.com",
        recipients=["user@example.com"],
        body="Your bank statement has been generated."
    )
    
    cleaned = clean_email(email)
    
    # Test rule-based first
    rule_result = rule_based_classify(cleaned)
    full_result = classify_email(cleaned)
    
    print(f"\nEmail: {email.subject}")
    if rule_result:
        print(f"Rule-based: {rule_result.category} (confidence: {rule_result.confidence})")
        print(f"Full pipeline: {full_result.category} (confidence: {full_result.confidence})")
        
        # Rule-based should be used (same category)
        if rule_result.category == full_result.category:
            print("Result: PASS - Rule-based classification used")
            return True
        else:
            print("Result: FAIL - Rule-based not used")
            return False
    else:
        print("Result: SKIP - No rule match (will use AI)")
        return True


def run_all_tests():
    """Run all test suites."""
    print("\n" + "=" * 60)
    print("FEATURE 1: END-TO-END TEST SUITE")
    print("=" * 60)
    
    results = []
    
    results.append(("Rule Engine", test_rule_engine()))
    results.append(("Confidence Thresholds", test_confidence_thresholds()))
    results.append(("Full Pipeline", test_full_pipeline()))
    results.append(("Rule vs AI Priority", test_rule_based_vs_ai()))
    
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    for test_name, passed in results:
        status = "PASS" if passed else "FAIL"
        print(f"{test_name}: {status}")
    
    all_passed = all(result[1] for result in results)
    
    if all_passed:
        print("\nAll tests PASSED. Feature 1 is working correctly!")
    else:
        print("\nSome tests FAILED. Please review the issues above.")
    
    return all_passed


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)

