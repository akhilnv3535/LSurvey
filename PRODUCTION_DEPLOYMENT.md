# Production Deployment Guide

## 🚀 Deployment Checklist

### Pre-Deployment (Local Testing)
- [x] Run test suite (`python test_api.py`)
- [x] Verify rate limiting works (5/hour)
- [x] Verify duplicate detection (24h window)
- [x] Check all error responses (400, 409, 422, 429, 500)
- [x] Test across multiple browsers
- [x] Verify mobile responsiveness
- [x] Test multi-language support

### Environment Setup
- [ ] Set up virtual environment
- [ ] Install dependencies: `pip install -r requirements.txt`
- [ ] Create `.env` file with configuration
- [ ] Set up PostgreSQL database (production)

### Database Migration
- [ ] Backup SQLite database
- [ ] Create PostgreSQL database
- [ ] Update connection string
- [ ] Run migrations
- [ ] Verify data integrity

### Security Configuration
- [ ] Enable HTTPS/SSL
- [ ] Configure CORS properly (not wildcard)
- [ ] Set up authentication for `/stats` endpoint
- [ ] Enable HSTS headers
- [ ] Add rate limit headers to responses

## 📦 Production Dependencies

### Recommended Stack
```bash
# Web Server
pip install uvicorn gunicorn

# Database (Production)
pip install psycopg2-binary  # PostgreSQL driver

# Security
pip install python-dotenv
pip install cryptography

# Monitoring
pip install prometheus-client

# Performance
pip install httpx  # Async HTTP client
```

### Updated requirements.txt for production
```
fastapi==0.104.1
uvicorn==0.24.0
gunicorn==21.2.0
sqlalchemy==2.0.23
psycopg2-binary==2.9.9
python-dotenv==1.0.0
pydantic==2.5.0
pydantic-settings==2.1.0
requests==2.31.0
```

## 🔧 Configuration (.env)

```env
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/survey_db

# Server
ENVIRONMENT=production
DEBUG=false
API_HOST=0.0.0.0
API_PORT=8000
API_WORKERS=4

# Security
ALLOWED_ORIGINS=https://example.com,https://www.example.com
SECRET_KEY=your-secret-key-here

# Rate Limiting
RATE_LIMIT_REQUESTS=5
RATE_LIMIT_WINDOW=3600

# Duplicate Detection Window (hours)
DUPLICATE_WINDOW=24

# Logging
LOG_LEVEL=INFO
LOG_FILE=/var/log/survey/api.log
```

## 🐳 Docker Deployment

### Dockerfile
```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY app.py .
COPY surveyindex.html .

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=40s --retries=3 \
  CMD python -c "import requests; requests.get('http://localhost:8000/health')"

# Run application
CMD ["gunicorn", "app:app", "--workers", "4", "--worker-class", "uvicorn.workers.UvicornWorker", "--bind", "0.0.0.0:8000"]
```

### docker-compose.yml
```yaml
version: '3.8'

services:
  web:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://survey:survey@db:5432/survey_db
      - ENVIRONMENT=production
    depends_on:
      - db
    restart: unless-stopped
    volumes:
      - ./logs:/var/log/survey

  db:
    image: postgres:15-alpine
    environment:
      - POSTGRES_USER=survey
      - POSTGRES_PASSWORD=survey
      - POSTGRES_DB=survey_db
    volumes:
      - postgres_data:/var/lib/postgresql/data
    restart: unless-stopped

volumes:
  postgres_data:
```

### Deploy with Docker
```bash
docker-compose up -d
docker-compose logs -f web
```

## 🌐 Nginx Configuration

### /etc/nginx/sites-available/survey
```nginx
upstream survey_api {
    server 127.0.0.1:8000;
}

server {
    listen 80;
    server_name example.com www.example.com;
    
    # Redirect to HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name example.com www.example.com;
    
    # SSL certificates
    ssl_certificate /etc/letsencrypt/live/example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/example.com/privkey.pem;
    
    # Security headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    
    # Rate limiting at Nginx level (optional)
    limit_req_zone $binary_remote_addr zone=survey_api:10m rate=10r/s;
    limit_req zone=survey_api burst=20 nodelay;
    
    location / {
        proxy_pass http://survey_api;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_buffering off;
    }
    
    # Static files caching
    location ~ ^/(docs|openapi.json|favicon.ico)$ {
        proxy_pass http://survey_api;
        proxy_cache_valid 200 1h;
        expires 1h;
    }
}
```

### Enable Site
```bash
sudo ln -s /etc/nginx/sites-available/survey /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

## 📊 Systemd Service

### /etc/systemd/system/survey.service
```ini
[Unit]
Description=Survey API Service
After=network.target postgresql.service

[Service]
Type=notify
User=survey
WorkingDirectory=/home/survey/app
Environment="PATH=/home/survey/app/venv/bin"
ExecStart=/home/survey/app/venv/bin/gunicorn app:app \
    --workers 4 \
    --worker-class uvicorn.workers.UvicornWorker \
    --bind unix:/tmp/survey.sock \
    --access-logfile /var/log/survey/access.log \
    --error-logfile /var/log/survey/error.log
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

### Enable & Start Service
```bash
sudo systemctl daemon-reload
sudo systemctl enable survey
sudo systemctl start survey
sudo systemctl status survey
```

## 📊 Monitoring & Logging

### 1. Application Logging
```python
# Add to app.py
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/var/log/survey/app.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)
```

### 2. Prometheus Metrics
```python
from prometheus_client import Counter, Histogram, generate_latest

submissions = Counter('survey_submissions_total', 'Total submissions')
duplicates = Counter('survey_duplicates_total', 'Total duplicates')
request_duration = Histogram('survey_request_duration_seconds', 'Request duration')
```

### 3. Health Checks
```bash
# Monitor via cron (every 5 minutes)
*/5 * * * * curl -f http://localhost:8000/health || systemctl restart survey
```

## 🔄 PostgreSQL Migration

### From SQLite to PostgreSQL

1. **Export SQLite data**
```python
import json
from sqlalchemy.orm import Session

db = SessionLocal()
responses = db.query(Response).all()
data = [{'id': r.id, 'user_signature': r.user_signature, ...} for r in responses]
with open('backup.json', 'w') as f:
    json.dump(data, f)
```

2. **Update connection string**
```python
DATABASE_URL = "postgresql://user:pass@localhost/survey_db"
```

3. **Create tables using SQLAlchemy**
```python
Base.metadata.create_all(bind=engine)
```

4. **Import data**
```python
for item in data:
    response = Response(**item)
    db.add(response)
db.commit()
```

## 🧹 Database Maintenance

### Daily Backup
```bash
#!/bin/bash
# backup.sh
pg_dump survey_db | gzip > /backups/survey_$(date +%Y%m%d).sql.gz
```

### Archive Old Data
```sql
-- Archive responses older than 90 days
INSERT INTO responses_archive 
SELECT * FROM responses WHERE submitted_at < NOW() - INTERVAL '90 days';

DELETE FROM responses WHERE submitted_at < NOW() - INTERVAL '90 days';
```

### Optimize Database
```sql
-- PostgreSQL maintenance
VACUUM ANALYZE responses;
VACUUM ANALYZE answers;
REINDEX TABLE responses;
```

## 🔑 Environment Variables (Production)

```bash
# Only in production server
export DATABASE_URL="postgresql://user:pass@localhost/survey_db"
export ENVIRONMENT="production"
export API_WORKERS="8"
export ALLOWED_ORIGINS="https://example.com"
```

## 📈 Performance Tuning

### PostgreSQL Configuration
```ini
# /etc/postgresql/15/main/postgresql.conf
shared_buffers = 256MB
effective_cache_size = 1GB
work_mem = 16MB
maintenance_work_mem = 64MB
```

### Gunicorn Workers
```bash
# Formula: (2 × CPU_cores) + 1
# For 4-core server: (2 × 4) + 1 = 9 workers
gunicorn app:app --workers 9 --worker-class uvicorn.workers.UvicornWorker
```

## ✅ Final Testing Checklist

- [ ] Test `/health` endpoint
- [ ] Test `/stats` endpoint (after securing)
- [ ] Test survey submission from new client
- [ ] Test duplicate detection
- [ ] Test rate limiting (submit 6 times in minute)
- [ ] Test invalid inputs (missing fields)
- [ ] Verify database data persistence
- [ ] Check response times (should be <200ms)
- [ ] Test across different browsers
- [ ] Test mobile responsiveness
- [ ] Verify HTTPS works
- [ ] Test under load (use Apache Bench or k6)

## 🐛 Troubleshooting Deployment

### Port Already in Use
```bash
lsof -i :8000
kill -9 <PID>
```

### Permission Denied
```bash
sudo chown -R survey:survey /home/survey/app
```

### Database Connection Failed
```bash
psql -h localhost -U survey -d survey_db  # Test connection
```

### Logs Location
```bash
tail -f /var/log/survey/access.log
tail -f /var/log/survey/error.log
tail -f /var/log/survey/app.log
```

## 📞 Support & Monitoring

- Monitor `/stats` endpoint regularly
- Set up alerts for 429 errors (rate limit exceeded)
- Track database size growth
- Monitor CPU/memory usage
- Set up SSL certificate renewal (Let's Encrypt: certbot)

---

**Status:** Production Ready ✅
**Last Updated:** March 24, 2026
