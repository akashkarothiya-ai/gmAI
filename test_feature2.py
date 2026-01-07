"""
End-to-end test suite for Feature 2: Refining Daily Briefing Ergonomics.

This script tests:
1. Date extraction from various formats
2. Action summary extraction
3. Urgency score calculation
4. Priority sorting
5. Briefing formatting and structure
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from core.models import EmailMessage, ClassificationResult
from processing.generate import (
    extract_deadline_date,
    extract_action_summary,
    calculate_urgency_score,
    sort_by_priority,
    format_deadline_display,
    build_briefing,
    group_by_category
)


def test_date_extraction():
    """Test deadline date extraction from various formats."""
    print("=" * 60)
    print("TEST 1: Date Extraction")
    print("=" * 60)
    
    test_cases = [
        {
            "name": "Month Day, Year format",
            "subject": "Bill Due - January 15, 2025",
            "body": "Your bill is due by January 15, 2025",
            "expected": "2025-01-15"
        },
        {
            "name": "Short month format",
            "subject": "Deadline: Jan 20, 2025",
            "body": "Submit by Jan 20, 2025",
            "expected": "2025-01-20"
        },
        {
            "name": "DD-MM-YYYY format",
            "subject": "Due date 15-01-2025",
            "body": "Payment due on 15-01-2025",
            "expected": "2025-01-15"
        },
        {
            "name": "ISO format",
            "subject": "Expires 2025-01-25",
            "body": "Expiry date: 2025-01-25",
            "expected": "2025-01-25"
        },
        {
            "name": "Due by format",
            "subject": "Payment due by Feb 10",
            "body": "Please pay by Feb 10",
            "expected": f"{datetime.now().year}-02-10"
        },
        {
            "name": "No date",
            "subject": "General notice",
            "body": "This has no specific date",
            "expected": None
        }
    ]
    
    passed = 0
    failed = 0
    
    for test in test_cases:
        result = extract_deadline_date(test["subject"], test["body"])
        expected = test["expected"]
        
        print(f"\n{test['name']}")
        print(f"  Input: {test['subject']}")
        print(f"  Expected: {expected}")
        print(f"  Got: {result}")
        
        if result == expected:
            print("  Result: PASS")
            passed += 1
        else:
            print("  Result: FAIL")
            failed += 1
    
    print(f"\nDate Extraction Tests: {passed} passed, {failed} failed")
    return failed == 0


def test_action_extraction():
    """Test action summary extraction."""
    print("\n" + "=" * 60)
    print("TEST 2: Action Summary Extraction")
    print("=" * 60)
    
    test_cases = [
        ("Please confirm your attendance", "Confirm"),
        ("Response required - verify your account", "Respond"),
        ("Security verification needed", "Verify"),
        ("Action required: review document", "Review"),
        ("Approval needed for request", "Approve"),
        ("Schedule your interview", "Schedule"),
        ("Payment due immediately", "Pay"),
        ("Submit your application", "Submit"),
        ("General update newsletter", "Update"),  # "update" is a valid action keyword
    ]
    
    passed = 0
    failed = 0
    
    for subject, expected in test_cases:
        result = extract_action_summary(subject)
        
        print(f"\nSubject: {subject}")
        print(f"  Expected: {expected}")
        print(f"  Got: {result}")
        
        if result == expected:
            print("  Result: PASS")
            passed += 1
        else:
            print("  Result: FAIL")
            failed += 1
    
    print(f"\nAction Extraction Tests: {passed} passed, {failed} failed")
    return failed == 0


def test_urgency_calculation():
    """Test urgency score calculation."""
    print("\n" + "=" * 60)
    print("TEST 3: Urgency Score Calculation")
    print("=" * 60)
    
    # Create test results with different scenarios
    tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
    next_week = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d")
    
    test_cases = [
        {
            "name": "High urgency ACTION with deadline tomorrow",
            "result": ClassificationResult(
                email_id="1",
                category="ACTION",
                subject="Urgent: Respond now",
                confidence=0.95,
                classifier_type="rule_based",
                extracted_date=tomorrow
            ),
            "min_score": 0.8
        },
        {
            "name": "DEADLINE next week",
            "result": ClassificationResult(
                email_id="2",
                category="DEADLINE",
                subject="Bill due next week",
                confidence=0.85,
                classifier_type="rule_based",
                extracted_date=next_week
            ),
            "min_score": 0.5
        },
        {
            "name": "Low priority FYI",
            "result": ClassificationResult(
                email_id="3",
                category="FYI",
                subject="Newsletter",
                confidence=0.6,
                classifier_type="ai"
            ),
            "min_score": 0.0
        }
    ]
    
    passed = 0
    failed = 0
    
    for test in test_cases:
        score = calculate_urgency_score(test["result"])
        
        print(f"\n{test['name']}")
        print(f"  Category: {test['result'].category}")
        print(f"  Confidence: {test['result'].confidence:.2f}")
        print(f"  Date: {test['result'].extracted_date}")
        print(f"  Urgency Score: {score:.2f}")
        print(f"  Minimum Expected: {test['min_score']:.2f}")
        
        if score >= test["min_score"]:
            print("  Result: PASS")
            passed += 1
        else:
            print("  Result: FAIL")
            failed += 1
    
    print(f"\nUrgency Calculation Tests: {passed} passed, {failed} failed")
    return failed == 0


def test_priority_sorting():
    """Test priority-based sorting."""
    print("\n" + "=" * 60)
    print("TEST 4: Priority Sorting")
    print("=" * 60)
    
    # Create ACTION results with different urgency
    actions = [
        ClassificationResult(
            email_id="1",
            category="ACTION",
            subject="Low priority",
            confidence=0.6,
            classifier_type="ai",
            urgency_score=0.5
        ),
        ClassificationResult(
            email_id="2",
            category="ACTION",
            subject="High priority",
            confidence=0.95,
            classifier_type="rule_based",
            urgency_score=0.9
        ),
        ClassificationResult(
            email_id="3",
            category="ACTION",
            subject="Medium priority",
            confidence=0.75,
            classifier_type="rule_based",
            urgency_score=0.7
        )
    ]
    
    sorted_actions = sort_by_priority(actions, "ACTION")
    
    print("\nACTION sorting (should be: High -> Medium -> Low):")
    for i, result in enumerate(sorted_actions, 1):
        print(f"  {i}. {result.subject} (urgency: {result.urgency_score:.2f})")
    
    # Test DEADLINE sorting
    today = datetime.now()
    deadlines = [
        ClassificationResult(
            email_id="4",
            category="DEADLINE",
            subject="Due next week",
            confidence=0.8,
            classifier_type="rule_based",
            extracted_date=(today + timedelta(days=7)).strftime("%Y-%m-%d"),
            urgency_score=0.6
        ),
        ClassificationResult(
            email_id="5",
            category="DEADLINE",
            subject="Due tomorrow",
            confidence=0.9,
            classifier_type="rule_based",
            extracted_date=(today + timedelta(days=1)).strftime("%Y-%m-%d"),
            urgency_score=0.9
        ),
        ClassificationResult(
            email_id="6",
            category="DEADLINE",
            subject="Due in 3 days",
            confidence=0.85,
            classifier_type="rule_based",
            extracted_date=(today + timedelta(days=3)).strftime("%Y-%m-%d"),
            urgency_score=0.8
        )
    ]
    
    sorted_deadlines = sort_by_priority(deadlines, "DEADLINE")
    
    print("\nDEADLINE sorting (should be: Tomorrow -> 3 days -> Next week):")
    for i, result in enumerate(sorted_deadlines, 1):
        print(f"  {i}. {result.subject} (date: {result.extracted_date})")
    
    # Verify sorting
    action_correct = (sorted_actions[0].subject == "High priority" and 
                     sorted_actions[2].subject == "Low priority")
    deadline_correct = (sorted_deadlines[0].subject == "Due tomorrow" and
                       sorted_deadlines[2].subject == "Due next week")
    
    if action_correct and deadline_correct:
        print("\nResult: PASS - All sorting correct")
        return True
    else:
        print("\nResult: FAIL - Sorting incorrect")
        return False


def test_briefing_formatting():
    """Test briefing generation and formatting."""
    print("\n" + "=" * 60)
    print("TEST 5: Briefing Formatting")
    print("=" * 60)
    
    # Create sample results
    tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
    
    results = [
        ClassificationResult(
            email_id="1",
            category="ACTION",
            subject="Security Alert - Verify Account",
            confidence=0.95,
            classifier_type="rule_based",
            action_summary="Verify",
            urgency_score=0.9
        ),
        ClassificationResult(
            email_id="2",
            category="DEADLINE",
            subject="Bill Payment Due",
            confidence=0.9,
            classifier_type="rule_based",
            extracted_date=tomorrow,
            urgency_score=0.85
        ),
        ClassificationResult(
            email_id="3",
            category="TRANSACTION",
            subject="Payment Received - Rs. 5000",
            confidence=0.92,
            classifier_type="rule_based",
            urgency_score=0.3
        ),
        ClassificationResult(
            email_id="4",
            category="FYI",
            subject="Weekly Newsletter",
            confidence=0.7,
            classifier_type="ai",
            urgency_score=0.1
        ),
        ClassificationResult(
            email_id="5",
            category="IGNORE",
            subject="Promotional Email",
            confidence=0.95,
            classifier_type="rule_based",
            urgency_score=0.0
        )
    ]
    
    grouped = group_by_category(results)
    briefing = build_briefing(grouped, user_name="Test User")
    
    print("\nGenerated Briefing:")
    print("-" * 60)
    print(briefing)
    print("-" * 60)
    
    # Verify key elements
    checks = [
        ("Header contains user name", "Test User" in briefing),
        ("Summary section exists", "INBOX SUMMARY" in briefing),
        ("Top priority section exists", "TOP PRIORITY" in briefing or "ACTION REQUIRED" in briefing),
        ("ACTION section has count", "ACTION REQUIRED (1)" in briefing),
        ("DEADLINE section exists", "DEADLINES" in briefing),
        ("Date displayed for deadline", "Jan 08" in briefing or "TODAY" in briefing or "Tomorrow" in briefing),  # Check for formatted date
        ("TRANSACTION section exists", "TRANSACTIONS" in briefing),
        ("FYI section exists", "FYI" in briefing),
        ("IGNORE section collapsed", "FILTERED & IGNORED" in briefing),
        ("Footer exists", "gmAI" in briefing)
    ]
    
    passed = 0
    failed = 0
    
    print("\nBriefing Validation:")
    for check_name, result in checks:
        status = "PASS" if result else "FAIL"
        print(f"  {check_name}: {status}")
        if result:
            passed += 1
        else:
            failed += 1
    
    print(f"\nBriefing Tests: {passed} passed, {failed} failed")
    return failed == 0


def run_all_tests():
    """Run all test suites."""
    print("\n" + "=" * 60)
    print("FEATURE 2: END-TO-END TEST SUITE")
    print("=" * 60)
    
    results = []
    
    results.append(("Date Extraction", test_date_extraction()))
    results.append(("Action Extraction", test_action_extraction()))
    results.append(("Urgency Calculation", test_urgency_calculation()))
    results.append(("Priority Sorting", test_priority_sorting()))
    results.append(("Briefing Formatting", test_briefing_formatting()))
    
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    for test_name, passed in results:
        status = "PASS" if passed else "FAIL"
        print(f"{test_name}: {status}")
    
    all_passed = all(result[1] for result in results)
    
    if all_passed:
        print("\nAll tests PASSED. Feature 2 is working correctly!")
    else:
        print("\nSome tests FAILED. Please review the issues above.")
    
    return all_passed


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
