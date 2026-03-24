# Production Deployment Guide

## Environment Variables Setup

Create a `.env` file in the deployment directory with the following configuration:

### Development Mode
```
ENV=development
DATABASE_URL=sqlite:///./survey.db
ALLOWED_ORIGINS=http://localhost:3000
ADMIN_API_KEY=dev-key-change-in-production
RATE_LIMIT_REQUESTS=10
RATE_LIMIT_WINDOW=3600
LOG_LEVEL=DEBUG
```

### Production Mode with PostgreSQL

```
ENV=production
DATABASE_URL=postgresql://username:password@db.example.com:5432/survey_db
ALLOWED_ORIGINS=https://survey.example.com,https://app.example.com
ADMIN_API_KEY=<generate-strong-random-key>
RATE_LIMIT_REQUESTS=5
RATE_LIMIT_WINDOW=3600
LOG_LEVEL=INFO
```

### Production Mode with SQL Server

```
ENV=production
DATABASE_URL=mssql+pyodbc://username:password@server.database.windows.net/survey_db?driver=ODBC+Driver+17+for+SQL+Server
ALLOWED_ORIGINS=https://survey.example.com,https://app.example.com
ADMIN_API_KEY=<generate-strong-random-key>
RATE_LIMIT_REQUESTS=5
RATE_LIMIT_WINDOW=3600
LOG_LEVEL=INFO
```

## Security Features Implemented

### 1. **Environment Variables** ✅
- Database URL configurable (supports SQLite, PostgreSQL, SQL Server)
- CORS origins restricted to specific domains
- Admin API key for `/stats` endpoint protection
- Log level configurable

### 2. **Security Headers** ✅
All responses include:
- `X-Content-Type-Options: nosniff` - Prevents MIME type sniffing
- `X-Frame-Options: DENY` - Prevents clickjacking
- `X-XSS-Protection: 1; mode=block` - XSS protection
- `Strict-Transport-Security` - Enforces HTTPS
- `Content-Security-Policy` - Restricts resource loading
- `Referrer-Policy` - Controls referrer information
- `Permissions-Policy` - Restricts browser features

### 3. **Logging** ✅
- Structured logging with timestamps
- Different log levels (DEBUG, INFO, WARNING, ERROR)
- Error tracking with exception info
- Audit logging for admin access and suspicious activity

### 4. **Authentication** ✅
- `/stats` endpoint requires `Authorization: Bearer <ADMIN_API_KEY>` header
- API key disabled in development by default

### 5. **CORS** ✅
- Restricted to specific origins (configurable)
- Only allows GET and POST methods
- Specific headers allowed

### 6. **Rate Limiting** ✅
- Configurable requests per time window
- Per-IP tracking
- 429 responses when exceeded

### 7. **Production Mode** ✅
- API docs (`/docs`, `/openapi.json`) disabled in production
- Generic error messages (no stack traces to clients)
- SQL logging disabled in production

## Installation & Deployment

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Set Environment Variables
```bash
# Linux/macOS
export ENV=production
export DATABASE_URL=postgresql://...
export ADMIN_API_KEY=<strong-key>
export ALLOWED_ORIGINS=https://example.com

# Windows PowerShell
$env:ENV="production"
$env:DATABASE_URL="postgresql://..."
$env:ADMIN_API_KEY="<strong-key>"
$env:ALLOWED_ORIGINS="https://example.com"
```

### 3. Run with Gunicorn (Recommended for Production)
```bash
gunicorn -w 4 -b 0.0.0.0:8000 app:app --access-logfile - --error-logfile -
```

### 4. Using Docker
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:8000", "app:app"]
```

## Admin Stats Access

To access statistics in production:

```bash
curl -X GET "https://your-domain.com/stats" \
  -H "Authorization: Bearer your-admin-api-key"
```

## Monitoring

### Health Check
```bash
curl https://your-domain.com/health
```

### Logs
Monitor application logs to track:
- Authentication failures
- Rate limit violations
- Database errors
- Survey submissions

## Security Checklist

- [ ] Change `ADMIN_API_KEY` to a strong random value
- [ ] Set `ALLOWED_ORIGINS` to your specific domains
- [ ] Use PostgreSQL or SQL Server (not SQLite) in production
- [ ] Set `ENV=production`
- [ ] Configure `LOG_LEVEL=INFO` (or WARNING for high-traffic)
- [ ] Enable HTTPS/SSL in your reverse proxy
- [ ] Use connection pooling for database
- [ ] Remove `.env` file from version control (use `.env.example`)
- [ ] Implement Rate Limit with Redis for distributed deployments
- [ ] Use environment secrets management (AWS Secrets, Azure Key Vault, etc.)

## Database Setup Examples

### PostgreSQL
```bash
# Install adapter
pip install psycopg2-binary

# DATABASE_URL format
postgresql://username:password@localhost:5432/survey_db
```

### SQL Server  
```bash
# Install adapter
pip install pyodbc

# DATABASE_URL format
mssql+pyodbc://username:password@server/database?driver=ODBC+Driver+17+for+SQL+Server
```

## Troubleshooting

### Logs show "Change to specific domains in production"
- Set `ALLOWED_ORIGINS` environment variable to your domain(s)

### Cannot connect to database
- Verify `DATABASE_URL` environment variable is correct
- Check database is running and accessible
- Verify credentials have proper permissions

### Rate limiting not working as expected
- Adjust `RATE_LIMIT_REQUESTS` and `RATE_LIMIT_WINDOW` environment variables
- Note: In-memory rate limiter resets on app restart (use Redis for persistence)

### Stats endpoint returns 401 Unauthorized
- Verify you're sending `Authorization: Bearer <ADMIN_API_KEY>` header
- Confirm `ADMIN_API_KEY` matches the environment variable
