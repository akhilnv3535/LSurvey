import requests
import json
import hashlib
from datetime import datetime
import time

BASE_URL = "http://127.0.0.1:8000"

print("=" * 60)
print("SURVEY API INTEGRATION TEST")
print("=" * 60)

# Test 1: Health check
print("\n[TEST 1] Health Check")
try:
    resp = requests.get(f"{BASE_URL}/health")
    print(f"✓ Status: {resp.status_code}")
    print(f"  Response: {json.dumps(resp.json(), indent=2)}")
except Exception as e:
    print(f"✗ Error: {e}")

# Test 2: Get stats before submission
print("\n[TEST 2] Get Stats (Before Submission)")
try:
    resp = requests.get(f"{BASE_URL}/stats")
    print(f"✓ Status: {resp.status_code}")
    print(f"  Response: {json.dumps(resp.json(), indent=2)}")
except Exception as e:
    print(f"✗ Error: {e}")

# Test 3: Submit valid survey response
print("\n[TEST 3] Submit Valid Survey Response")
signature = hashlib.sha256(b"test-user-1").hexdigest()
payload = {
    "q1": ["Visual (seeing and reading)", "Auditory (listening)"],
    "q2": ["Hands-on activities (learning by doing)", "Online videos"],
    "q3": 0,  # "Alone" = index 0
    "q4": 0,  # "Daily" = index 0
    "q5": "This is my ideal learning environment.",
    "q6": ["I break them into smaller steps"],
    "q7": ["Quizzes", "Projects"],
    "q8": ["Lack of motivation"],
    "q9": "Nothing else to share.",
    "q10": 0,  # "Yes"
    "q11": 0,  # "Yes"
    "q12": 1,  # "No"
    "q13": 5,  # Rating 5
    "q14": 1,  # "No"
    "q15": 0,  # "Yes"
    "q16": "AI could help with automation.",
    "q17": 0,  # "Yes"
    "q18": 5,  # Hearts 5
    "q19": 0,  # "Yes"
    "q20": "John Doe",
    "user_signature": signature,
    "user_agent": "Test Client"
}

try:
    resp = requests.post(f"{BASE_URL}/submit-survey", json=payload)
    print(f"✓ Status: {resp.status_code}")
    print(f"  Response: {json.dumps(resp.json(), indent=2)}")
except Exception as e:
    print(f"✗ Error: {e}")

# Test 4: Try duplicate submission (should fail)
print("\n[TEST 4] Duplicate Submission Test (Should Fail)")
try:
    resp = requests.post(f"{BASE_URL}/submit-survey", json=payload)
    print(f"✗ Status: {resp.status_code} (Expected 409)")
    if resp.status_code == 409:
        print(f"✓ Duplicate correctly rejected!")
        print(f"  Response: {json.dumps(resp.json(), indent=2)}")
    else:
        print(f"  Response: {json.dumps(resp.json(), indent=2)}")
except Exception as e:
    print(f"✗ Error: {e}")

# Test 5: Submit different user
print("\n[TEST 5] Submit Different User")
signature2 = hashlib.sha256(b"test-user-2").hexdigest()
payload2 = payload.copy()
payload2["user_signature"] = signature2
payload2["q20"] = "Jane Smith"

try:
    resp = requests.post(f"{BASE_URL}/submit-survey", json=payload2)
    print(f"✓ Status: {resp.status_code}")
    print(f"  Response: {json.dumps(resp.json(), indent=2)}")
except Exception as e:
    print(f"✗ Error: {e}")

# Test 6: Rate limiting test
print("\n[TEST 6] Rate Limiting Test (5/hour limit)")
print("  Attempting 5 rapid submissions from different users...")
success_count = 0
for i in range(5):
    sig = hashlib.sha256(f"test-user-{i+100}".encode()).hexdigest()
    test_payload = payload.copy()
    test_payload["user_signature"] = sig
    test_payload["q20"] = f"User {i+100}"
    
    try:
        resp = requests.post(f"{BASE_URL}/submit-survey", json=test_payload)
        if resp.status_code == 200:
            success_count += 1
            print(f"  ✓ Submission {i+1}: Success")
        else:
            print(f"  ✗ Submission {i+1}: {resp.status_code} - {resp.json()['detail']}")
    except Exception as e:
        print(f"  ✗ Submission {i+1}: Error - {e}")

print(f"\n  Total successful: {success_count}/5")

# Test 7: Try 6th submission (should be rate limited)
print("\n[TEST 7] Rate Limit Exceeded Test")
sig = hashlib.sha256(b"test-user-999").hexdigest()
test_payload = payload.copy()
test_payload["user_signature"] = sig

try:
    resp = requests.post(f"{BASE_URL}/submit-survey", json=test_payload)
    if resp.status_code == 429:
        print(f"✓ Rate limit correctly enforced!")
        print(f"  Status: {resp.status_code}")
        print(f"  Response: {json.dumps(resp.json(), indent=2)}")
    else:
        print(f"✗ Expected 429, got {resp.status_code}")
        print(f"  Response: {json.dumps(resp.json(), indent=2)}")
except Exception as e:
    print(f"✗ Error: {e}")

# Test 8: Final stats
print("\n[TEST 8] Final Stats")
try:
    resp = requests.get(f"{BASE_URL}/stats")
    print(f"✓ Status: {resp.status_code}")
    print(f"  Response: {json.dumps(resp.json(), indent=2)}")
except Exception as e:
    print(f"✗ Error: {e}")

# Test 9: Invalid submission (missing signature)
print("\n[TEST 9] Invalid Submission (Missing Signature)")
invalid_payload = payload.copy()
del invalid_payload["user_signature"]

try:
    resp = requests.post(f"{BASE_URL}/submit-survey", json=invalid_payload)
    print(f"✗ Status: {resp.status_code} (Expected 400 or 422)")
    print(f"  Response: {json.dumps(resp.json(), indent=2)}")
except Exception as e:
    print(f"✓ Correctly rejected invalid payload")
    print(f"  Error: {e}")

print("\n" + "=" * 60)
print("TEST SUITE COMPLETE")
print("=" * 60)
