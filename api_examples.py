#!/usr/bin/env python3
"""
Quick Reference: API Testing Examples

Run specific tests:
    python api_examples.py --test submit
    python api_examples.py --test rate-limit
    python api_examples.py --test duplicate
"""

import requests
import json
import hashlib
import time
from datetime import datetime

BASE_URL = "http://127.0.0.1:8000"

def generate_signature(user_id: str) -> str:
    """Generate user fingerprint"""
    return hashlib.sha256(user_id.encode()).hexdigest()


def make_request(user_id: str, name: str = "User") -> dict:
    """Make a survey submission request"""
    signature = generate_signature(user_id)
    
    payload = {
        "q1": ["Visual (seeing and reading)"],
        "q2": ["Online videos"],
        "q3": 0,  # Single select
        "q4": 1,
        "q5": "Sample response",
        "q6": ["I break them into smaller steps"],
        "q7": ["Quizzes"],
        "q8": ["Procrastination"],
        "q9": "Additional notes",
        "q10": 0,
        "q11": 1,
        "q12": 0,
        "q13": 4,  # Rating 1-5
        "q14": 1,
        "q15": 0,
        "q16": "AI ideas here",
        "q17": 1,
        "q18": 4,  # Hearts 1-5
        "q19": 0,
        "q20": name,
        "user_signature": signature,
        "user_agent": "Test Client"
    }
    
    response = requests.post(f"{BASE_URL}/submit-survey", json=payload)
    return {
        "status_code": response.status_code,
        "data": response.json(),
        "user_id": user_id,
        "timestamp": datetime.now().isoformat()
    }


# ════════════════════════════════════════════════════════════════
# EXAMPLE 1: Health Check
# ════════════════════════════════════════════════════════════════
def example_health_check():
    """Check if API is healthy"""
    print("\n" + "="*60)
    print("EXAMPLE 1: Health Check")
    print("="*60)
    
    resp = requests.get(f"{BASE_URL}/health")
    print(f"Status: {resp.status_code}")
    print(f"Response: {json.dumps(resp.json(), indent=2)}")


# ════════════════════════════════════════════════════════════════
# EXAMPLE 2: Valid Submission
# ════════════════════════════════════════════════════════════════
def example_valid_submission():
    """Submit a valid survey"""
    print("\n" + "="*60)
    print("EXAMPLE 2: Valid Submission")
    print("="*60)
    
    result = make_request("user-001", "John Doe")
    
    if result["status_code"] == 200:
        print(f"✓ Submission successful!")
        print(f"  Response ID: {result['data']['response_id']}")
        print(f"  Answers saved: {result['data']['answers_saved']}")
    else:
        print(f"✗ Submission failed: {result['status_code']}")
        print(f"  Error: {result['data']}")


# ════════════════════════════════════════════════════════════════
# EXAMPLE 3: Duplicate Detection
# ════════════════════════════════════════════════════════════════
def example_duplicate_detection():
    """Submit the same user twice (should fail)"""
    print("\n" + "="*60)
    print("EXAMPLE 3: Duplicate Detection")
    print("="*60)
    
    user_id = "user-duplicate-test"
    
    # First submission
    result1 = make_request(user_id, "User 1")
    print(f"First submission: {result1['status_code']}")
    if result1["status_code"] == 200:
        print("  ✓ Success")
    
    # Second submission (identical user)
    result2 = make_request(user_id, "User 1")
    print(f"Second submission: {result2['status_code']}")
    if result2["status_code"] == 409:
        print("  ✓ Correctly rejected as duplicate!")
        print(f"  Message: {result2['data']['detail']}")
    else:
        print(f"  ✗ Should have been rejected!")


# ════════════════════════════════════════════════════════════════
# EXAMPLE 4: Rate Limiting
# ════════════════════════════════════════════════════════════════
def example_rate_limiting():
    """Test rate limiting (5 submissions per hour per IP)"""
    print("\n" + "="*60)
    print("EXAMPLE 4: Rate Limiting (5/hour)")
    print("="*60)
    
    print("Attempting 6 rapid submissions...")
    
    for i in range(6):
        result = make_request(f"rate-test-user-{i}", f"User {i}")
        status = result["status_code"]
        
        if status == 200:
            print(f"  Submission {i+1}: ✓ Success (200)")
        elif status == 429:
            print(f"  Submission {i+1}: ✗ Rate limited (429)")
            print(f"       Message: {result['data']['detail']}")
        elif status == 409:
            print(f"  Submission {i+1}: ✗ Duplicate (409) - clear DB first")
        else:
            print(f"  Submission {i+1}: ✗ Error {status}")


# ════════════════════════════════════════════════════════════════
# EXAMPLE 5: Statistics
# ════════════════════════════════════════════════════════════════
def example_get_statistics():
    """Get API statistics"""
    print("\n" + "="*60)
    print("EXAMPLE 5: Statistics")
    print("="*60)
    
    resp = requests.get(f"{BASE_URL}/stats")
    stats = resp.json()
    
    print(f"Total responses: {stats['total_responses']}")
    print(f"Duplicate attempts: {stats['duplicate_attempts']}")
    print(f"Last 24 hours: {stats['last_24h']}")
    print(f"Last updated: {stats['timestamp']}")


# ════════════════════════════════════════════════════════════════
# EXAMPLE 6: Invalid Request
# ════════════════════════════════════════════════════════════════
def example_invalid_request():
    """Submit invalid data (missing required field)"""
    print("\n" + "="*60)
    print("EXAMPLE 6: Invalid Request")
    print("="*60)
    
    # Payload missing user_signature
    invalid_payload = {
        "q1": ["Visual"],
        "q2": ["Online videos"],
        "q3": 0,
        # ... missing many required fields
    }
    
    resp = requests.post(f"{BASE_URL}/submit-survey", json=invalid_payload)
    print(f"Status: {resp.status_code}")
    if resp.status_code != 200:
        print(f"✓ Correctly rejected")
        print(f"  Error details: (truncated)")
        errors = resp.json()["detail"]
        if isinstance(errors, list) and len(errors) > 0:
            print(f"    First error: {errors[0]['msg']}")


# ════════════════════════════════════════════════════════════════
# EXAMPLE 7: Multi-Language Support
# ════════════════════════════════════════════════════════════════
def example_multi_language():
    """Show that frontend supports multiple languages"""
    print("\n" + "="*60)
    print("EXAMPLE 7: Multi-Language Support")
    print("="*60)
    
    print("Frontend automatically detects language from browser:")
    print("  🇺🇸 English - US, GB, AU")
    print("  🇩🇪 Deutsch - DE, AT, CH")
    print("  🇲🇽 Español - MX, ES, AR")
    print("  🇧🇷 Português - BR, PT")
    print("\nVisit http://127.0.0.1:8000 to see auto-detection in action")


# ════════════════════════════════════════════════════════════════
# EXAMPLE 8: Load Test
# ════════════════════════════════════════════════════════════════
def example_load_test(num_requests: int = 3):
    """Simulate multiple submissions with timing"""
    print("\n" + "="*60)
    print(f"EXAMPLE 8: Load Test ({num_requests} requests)")
    print("="*60)
    
    times = []
    success = 0
    failed = 0
    
    for i in range(num_requests):
        start = time.time()
        result = make_request(f"load-test-{i}", f"Load Test User {i}")
        elapsed = time.time() - start
        times.append(elapsed)
        
        if result["status_code"] == 200:
            success += 1
            print(f"  Request {i+1}: ✓ {elapsed*1000:.1f}ms")
        else:
            failed += 1
            print(f"  Request {i+1}: ✗ {result['status_code']}")
    
    if times:
        print(f"\nResults:")
        print(f"  Successful: {success}")
        print(f"  Failed: {failed}")
        print(f"  Avg Time: {sum(times)/len(times)*1000:.1f}ms")
        print(f"  Min Time: {min(times)*1000:.1f}ms")
        print(f"  Max Time: {max(times)*1000:.1f}ms")


# ════════════════════════════════════════════════════════════════
# EXAMPLE 9: User Fingerprint Demo
# ════════════════════════════════════════════════════════════════
def example_fingerprint_demo():
    """Show how fingerprinting works"""
    print("\n" + "="*60)
    print("EXAMPLE 9: User Fingerprint Generation")
    print("="*60)
    
    user_id = "fingerprint-demo"
    signature = generate_signature(user_id)
    
    print(f"User ID: {user_id}")
    print(f"SHA-256 Hash: {signature}")
    print(f"Hash length: {len(signature)} characters")
    print("\nFrontend generates hash from:")
    print("  • User Agent")
    print("  • Browser Language")
    print("  • Timezone")
    print("  • Screen Resolution")
    print("  • CPU Cores")
    print("  • Device Memory")
    print("  • Canvas Fingerprint")


# ════════════════════════════════════════════════════════════════
# Main
# ════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    import sys
    
    # Run all examples or specific one
    if len(sys.argv) > 1 and sys.argv[1] == "--test":
        test_name = sys.argv[2] if len(sys.argv) > 2 else "all"
        
        if test_name == "health":
            example_health_check()
        elif test_name == "submit":
            example_valid_submission()
        elif test_name == "duplicate":
            example_duplicate_detection()
        elif test_name == "rate-limit":
            example_rate_limiting()
        elif test_name == "stats":
            example_get_statistics()
        elif test_name == "invalid":
            example_invalid_request()
        elif test_name == "load":
            example_load_test(5)
        else:
            print("Unknown test. Available: health, submit, duplicate, rate-limit, stats, invalid, load")
    else:
        # Run all examples
        print("\n" + "█"*60)
        print("█ SURVEY API - EXAMPLES & QUICK REFERENCE")
        print("█"*60)
        
        example_health_check()
        example_fingerprint_demo()
        example_valid_submission()
        example_duplicate_detection()
        example_rate_limiting()
        example_get_statistics()
        example_invalid_request()
        example_multi_language()
        example_load_test(3)
        
        print("\n" + "="*60)
        print("✓ API Examples Complete")
        print("="*60)
        print("\nRun specific examples:")
        print("  python api_examples.py --test health")
        print("  python api_examples.py --test submit")
        print("  python api_examples.py --test duplicate")
        print("  python api_examples.py --test rate-limit")
        print("  python api_examples.py --test load")
