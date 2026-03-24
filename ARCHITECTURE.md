# System Architecture

## 🏗️ High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                         Client Browser                              │
│                                                                       │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ surveyindex.html                                            │   │
│  │                                                             │   │
│  │  generateUserFingerprint()                                 │   │
│  │    ↓                                                        │   │
│  │  SHA-256 Hash (Web Crypto API)                             │   │
│  │    ↓                                                        │   │
│  │  POST /submit-survey                                        │   │
│  │  {                                                          │   │
│  │    "q1": ["Option 1"],                                      │   │
│  │    "user_signature": "abc123...", ← 64-char hash          │   │
│  │    "user_agent": "Mozilla/..."                             │   │
│  │  }                                                          │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                            ↓ HTTPS                                   │
└─────────────────────────────────────────────────────────────────────┘
                             │
                ┌────────────┴────────────┐
                │                         │
                ↓                         ↓
        ┌──────────────┐        ┌─────────────────┐
        │   Nginx      │        │  Gunicorn       │
        │  Reverse     │        │  (4 workers)    │
        │  Proxy       │        │                 │
        │  Rate Limit  │        │  app:app        │
        └──────────────┘        └─────────────────┘
                ↓                         │
        ┌──────────────────────────────────┘
        │
        ↓
┌─────────────────────────────────────────────────────────────────────┐
│                        FastAPI Application                           │
│                                                                       │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ Rate Limiter (In-Memory)                                    │   │
│  │  • 5 submissions per hour per IP                            │   │
│  │  • Tracks requests: IP → [timestamps]                       │   │
│  │  • Returns 429 when exceeded                                │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                            ↓                                         │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ Validation Layer                                            │   │
│  │  • Pydantic schema validation                               │   │
│  │  • Check user_signature (min 32 chars)                      │   │
│  │  • HTTP 422 for invalid input                               │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                            ↓                                         │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ Duplicate Detection                                         │   │
│  │  • Query responses table for user_signature                 │   │
│  │  • Check submitted_at > NOW() - 24 hours                    │   │
│  │  • HTTP 409 if duplicate found                              │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                            ↓                                         │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ Data Processing                                             │   │
│  │  • Flatten multi-select into individual rows                │   │
│  │  • For each answer: create Answer(response_id, q_id, val)  │   │
│  │  • Bulk insert for performance                              │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                            ↓                                         │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ Database Layer (SQLAlchemy ORM)                             │   │
│  │  • responses table (store unique signatures)                │   │
│  │  • answers table (flat structure for analysis)              │   │
│  └─────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
                             ↓
        ┌────────────────────────────────────────┐
        │                                        │
        ↓                                        ↓
    ┌────────────┐                        ┌──────────────┐
    │  SQLite    │                        │  PostgreSQL  │
    │ (Dev)      │                        │  (Production)│
    │            │                        │              │
    │ survey.db  │                        │ survey_db    │
    └────────────┘                        └──────────────┘
```

## 📋 Request/Response Flow

### Success Path (HTTP 200)
```
1. Browser sends survey + user_signature (SHA-256 hash)
2. Nginx receives request → rate limit check
3. FastAPI validates Pydantic schema
4. Check rate limit: is_allowed(client_ip)
5. Query DB: SELECT FROM responses WHERE user_signature = X AND submitted_at > NOW() - 24h
6. Create Response record with user_signature
7. Flatten answers into individual rows
8. Bulk insert entries
9. COMMIT transaction
10. Return {"status": "success", "response_id": 1, "answers_saved": 23}
```

### Error Paths

#### HTTP 409 - Duplicate
```
1-4. Same as above
5. Query returns existing record
6. ROLLBACK
7. Return 409 with "Duplicate submission detected"
```

#### HTTP 429 - Rate Limited
```
1-2. Same as above
2a. Rate limiter checks: client_ip has 5+ requests in last hour
3. Return 429 "Rate limit exceeded"
```

#### HTTP 422 - Validation Error
```
1-2. Same as above
3. Pydantic validation fails (missing field, wrong type)
4. Return 422 with field error details
```

## 🗄️ Database Schema

### Responses Table
```sql
CREATE TABLE responses (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_signature VARCHAR(64) UNIQUE NOT NULL,    -- SHA-256 hash
    submitted_at DATETIME DEFAULT NOW(),
    ip_address VARCHAR(45),                         -- IPv4 or IPv6
    user_agent VARCHAR(256),
    is_duplicate BOOLEAN DEFAULT FALSE,
    
    INDEX idx_signature (user_signature),
    INDEX idx_submitted (submitted_at),
    INDEX idx_duplicate (is_duplicate)
);
```

### Answers Table
```sql
CREATE TABLE answers (
    id INT PRIMARY KEY AUTO_INCREMENT,
    response_id INT NOT NULL,
    question_id VARCHAR(10),                       -- q1, q2, etc.
    answer_value VARCHAR(255),                     -- Actual answer text
    submitted_at DATETIME DEFAULT NOW(),
    
    FOREIGN KEY (response_id) REFERENCES responses(id),
    INDEX idx_response (response_id),
    INDEX idx_question (question_id),
    INDEX idx_composite (response_id, question_id)
);
```

### Example Data

**responses:**
```
| id | user_signature | submitted_at | ip_address | user_agent | duplicate |
|----|---|---|---|---|---|
| 1 | abc123... | 2026-03-23 18:55:16 | 127.0.0.1 | Mozilla/... | false |
| 2 | def456... | 2026-03-23 18:55:17 | 127.0.0.1 | Mozilla/... | false |
```

**answers:**
```
| response_id | question_id | answer_value |
|---|---|---|
| 1 | q1 | Visual (seeing and reading) |
| 1 | q1 | Auditory (listening) |
| 1 | q2 | Online videos |
| 1 | q2 | Hands-on activities |
```

## 🔐 User Fingerprints

### Generation Process

```
Browser Properties:
├─ navigator.userAgent
├─ navigator.language
├─ Intl.DateTimeFormat().resolvedOptions().timeZone
├─ window.screen.width × window.screen.height × devicePixelRatio
├─ navigator.hardwareConcurrency
├─ navigator.deviceMemory
└─ Canvas fingerprint

         ↓
         
Combine into string:
  "Mozilla/5.0...::en-US::America/New_York::1920|1080|1::4::8::canvas-hash"

         ↓
         
Apply SHA-256 Hash (Web Crypto API):
  abc123def456...xyz (64 hexadecimal characters)

         ↓
         
Store in database:
  responses.user_signature = "abc123def456...xyz"
```

### Uniqueness Guarantees

- **Same browser/device/location**: Same fingerprint
- **Different browser**: Different fingerprint
- **Different timezone**: Different fingerprint
- **Canvas fingerprint**: Hardware-dependent variation

## 🎯 Rate Limiter Algorithm

```python
# Data structure:
requests = {
    "127.0.0.1": [1234567890, 1234567891, 1234567892, ...],
    "192.168.1.1": [5678901234],
}

# is_allowed(ip) logic:
1. now = time() [e.g., 1234567900]
2. clean_old_requests(ip)
   - Keep only: req_time where (now - req_time) < 3600
   - Remove: req_time where (now - req_time) >= 3600
3. Check limit:
   - If len(requests[ip]) >= 5: return False (rate limit exceeded)
4. Add request:
   - requests[ip].append(now)
   - return True (allowed)

# Example timeline:
Time 0: [] allowed ✓
Time 1: [0] allowed ✓
Time 2: [0,1] allowed ✓
Time 3: [0,1,2] allowed ✓
Time 4: [0,1,2,3] allowed ✓
Time 5: [0,1,2,3,4] blocked ✗ (5 requests)
Time 6: [0,1,2,3,4] blocked ✗ (5 requests)
...
Time 3601: [1] allowed ✓ (first request expired)
```

## 📊 Multi-Select Handling

### Frontend (Browser)
```
User clicks checkboxes:
  ☑ Visual (seeing and reading) [index 0]
  ☑ Auditory (listening) [index 1]
  ☐ Kinesthetic (doing and practicing)
  ☑ Reading / Writing [index 3]

Stored in memory:
  answers.q1 = Set {0, 1, 3}

On submit, converted to:
  "q1": ["Visual (seeing and reading)", "Auditory (listening)", "Reading / Writing"]
```

### Backend (Database)
```
Query: SELECT * FROM answers WHERE response_id = 1 AND question_id = 'q1'

Results:
  | response_id | question_id | answer_value |
  |---|---|---|
  | 1 | q1 | Visual (seeing and reading) |
  | 1 | q1 | Auditory (listening) |
  | 1 | q1 | Reading / Writing |

Analysis:
  SELECT answer_value, COUNT(*) 
  FROM answers 
  WHERE question_id = 'q1' 
  GROUP BY answer_value 
  ORDER BY COUNT(*) DESC
```

## 🔄 Data Flow Example

```
User submits survey:

Frontend:
┌─────────────────────────────┐
│ answers = {                 │
│   q1: ['Visual', 'Auditory']│
│   q3: 0,                    │
│   q20: 'John'               │
│   user_signature: 'abc123'  │
│ }                           │
└─────────────────────────────┘
         ↓ JSON
┌─────────────────────────────┐
│ POST /submit-survey         │
│ {                           │
│   "q1": ["Visual", ...]     │
│   "user_signature": "..."   │
│ }                           │
└─────────────────────────────┘
         ↓ HTTP
Backend (FastAPI):
┌─────────────────────────────┐
│ Rate Limit Check ✓          │
│ Duplicate Check ✓           │
│ Validation ✓                │
└─────────────────────────────┘
         ↓
┌─────────────────────────────┐
│ CREATE responses            │
│   id=1                      │
│   user_signature='abc123'   │
└─────────────────────────────┘
         ↓
┌─────────────────────────────┐
│ CREATE answers (multi-row)  │
│   (1, 'q1', 'Visual')      │
│   (1, 'q1', 'Auditory')    │
│   (1, 'q3', '0')           │
│   (1, 'q20', 'John')       │
└─────────────────────────────┘
         ↓
Database (SQLite/PostgreSQL):
┌─────────────────────────────┐
│ responses:                  │
│ | 1 | abc123 | ...         │
│                             │
│ answers:                    │
│ | 1 | 1 | q1 | Visual      │
│ | 2 | 1 | q1 | Auditory    │
│ | 3 | 1 | q3 | 0           │
│ | 4 | 1 | q20 | John       │
└─────────────────────────────┘
```

## 🚀 Scaling Considerations

### Current (Development)
- SQLite database (single file)
- Single uvicorn worker
- In-memory rate limiter
- Suitable for: <100 concurrent users

### Production (Small)
- PostgreSQL database
- 4 uvicorn workers
- Redis rate limiter (optional)
- Suitable for: 100-1000 concurrent users

### Production (Large)
- PostgreSQL with replication
- 8-16 uvicorn workers
- Redis for rate limiting + caching
- Nginx load balancer
- Kafka for event streaming (optional)
- Suitable for: 1000-100000+ concurrent users

---

**Architecture Version:** 1.0
**Last Updated:** March 24, 2026
