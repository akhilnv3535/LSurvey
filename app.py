from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from typing import List, Optional, Dict
from datetime import datetime, timedelta
import hashlib
import json
import os
import logging
from collections import defaultdict
from time import time
from functools import lru_cache
from dotenv import load_dotenv

from sqlalchemy import create_engine, Column, Integer, String, DateTime, Boolean, Index

# Load environment variables from .env file
load_dotenv()
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# ==============================
# CONFIGURATION & LOGGING
# ==============================
class Settings:
    """Load configuration from environment variables"""
    ENV: str = os.getenv("ENV", "development")
    DEBUG: bool = ENV == "development"
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./survey.db")
    ALLOWED_ORIGINS: List[str] = [
        origin.strip() for origin in os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",")
    ]
    ADMIN_API_KEY: str = os.getenv("ADMIN_API_KEY", "change-me-in-production")
    RATE_LIMIT_REQUESTS: int = int(os.getenv("RATE_LIMIT_REQUESTS", "5"))
    RATE_LIMIT_WINDOW: int = int(os.getenv("RATE_LIMIT_WINDOW", "3600"))
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO" if not DEBUG else "DEBUG")

# Setup logging
logging.basicConfig(
    level=getattr(logging, Settings.LOG_LEVEL),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)
logger.info(f"Starting Survey API in {Settings.ENV} mode")

# ==============================
# DB SETUP
# ==============================
# Configure SQLAlchemy connection based on database type
if Settings.DATABASE_URL.startswith("postgresql"):
    engine = create_engine(Settings.DATABASE_URL, pool_size=10, max_overflow=20, echo=Settings.DEBUG)
else:
    engine = create_engine(Settings.DATABASE_URL, connect_args={"check_same_thread": False}, echo=Settings.DEBUG)

SessionLocal = sessionmaker(bind=engine)

Base = declarative_base()

# ==============================
# DB MODELS
# ==============================

class Response(Base):
    __tablename__ = "responses"

    id = Column(Integer, primary_key=True, index=True)
    user_signature = Column(String, unique=True, index=True, nullable=False)
    submitted_at = Column(DateTime, default=datetime.utcnow, index=True)
    ip_address = Column(String, index=True, nullable=True)
    user_agent = Column(String, nullable=True)
    is_duplicate = Column(Boolean, default=False, index=True)


class Answer(Base):
    __tablename__ = "answers"

    id = Column(Integer, primary_key=True, index=True)
    response_id = Column(Integer, index=True, nullable=False)
    question_id = Column(String, index=True, nullable=False)
    answer_value = Column(String, nullable=False)
    submitted_at = Column(DateTime, default=datetime.utcnow, index=True)

    __table_args__ = (Index('idx_response_question', 'response_id', 'question_id'),)


Base.metadata.create_all(bind=engine)

# ==============================
# FASTAPI APP
# ==============================
app = FastAPI(
    title="Survey API",
    version="1.0.0",
    docs_url="/docs" if Settings.DEBUG else None,  # Disable docs in production
    openapi_url="/openapi.json" if Settings.DEBUG else None,
    debug=Settings.DEBUG
)

# ==============================
# STATIC FILES
# ==============================
# Mount static files (CSS, JS, etc.) at root so they're accessible from HTML
app.mount("/static", StaticFiles(directory=os.path.dirname(__file__)), name="static")

# ==============================
# MIDDLEWARE
# ==============================
# Extract hosts from origins for TrustedHostMiddleware
from urllib.parse import urlparse
allowed_hosts = []
if Settings.ALLOWED_ORIGINS != ["*"]:
    for origin in Settings.ALLOWED_ORIGINS:
        parsed = urlparse(origin)
        if parsed.netloc:
            allowed_hosts.append(parsed.netloc)
        elif origin != "*":
            allowed_hosts.append(origin)
    allowed_hosts.extend(["127.0.0.1:8000", "localhost:8000", "127.0.0.1", "localhost"])
else:
    allowed_hosts = ["*"]

# Trusted Host middleware
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=allowed_hosts
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=Settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)

# Security Headers middleware
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self' 'unsafe-inline'"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    return response


# ==============================
# RATE LIMITER (Custom In-Memory)
# ==============================
class RateLimiter:
    """Simple in-memory rate limiter"""
    def __init__(self, max_requests: int = 5, time_window: int = 3600):
        self.max_requests = max_requests
        self.time_window = time_window  # in seconds
        self.requests: Dict[str, List[float]] = defaultdict(list)
    
    def is_allowed(self, client_ip: str) -> bool:
        now = time()
        # Clean old requests
        self.requests[client_ip] = [
            req_time for req_time in self.requests[client_ip]
            if now - req_time < self.time_window
        ]
        
        # Check if limit exceeded
        if len(self.requests[client_ip]) >= self.max_requests:
            return False
        
        # Add current request
        self.requests[client_ip].append(now)
        return True
    
    def get_reset_time(self, client_ip: str) -> datetime:
        """Get when the rate limit resets for this client"""
        if client_ip in self.requests and self.requests[client_ip]:
            oldest = min(self.requests[client_ip])
            reset = datetime.fromtimestamp(oldest + self.time_window)
            return reset
        return datetime.utcnow() + timedelta(hours=1)


rate_limiter = RateLimiter(max_requests=Settings.RATE_LIMIT_REQUESTS, time_window=Settings.RATE_LIMIT_WINDOW)


# ==============================
# STATIC FILE SERVING
# ==============================
@app.get("/")
async def root():
    """Serve the main HTML file"""
    html_path = os.path.join(os.path.dirname(__file__), "index.html")
    if os.path.exists(html_path):
        logger.debug("Serving survey HTML")
        return FileResponse(html_path, media_type="text/html")
    logger.error("HTML file not found")
    return {"error": "Resource not found"} if not Settings.DEBUG else {"error": "HTML file not found"}


@app.get("/favicon.ico")
async def favicon():
    """Favicon endpoint"""
    return {"status": "ok"}

# ==============================
# REQUEST SCHEMA
# ==============================

class SurveyResponse(BaseModel):
    q1: List[str]
    q2: List[str]
    q3: str  # Changed from int to str - frontend sends text value
    q4: str  # Changed from int to str - frontend sends text value
    q5: Optional[str] = None
    q6: List[str]
    q7: List[str]
    q8: List[str]
    q9: Optional[str] = None
    q10: str  # Changed from int to str - frontend sends text value
    q11: str  # Changed from int to str - frontend sends text value
    q12: str  # Changed from int to str - frontend sends text value
    q13: int  # Rating scale 1-5, keep as int
    q14: str  # Changed from int to str - frontend sends text value
    q15: str  # Changed from int to str - frontend sends text value
    q16: Optional[str] = None
    q17: str  # Changed from int to str - frontend sends text value
    q18: int  # Hearts rating 1-5, keep as int
    q19: str  # Changed from int to str - frontend sends text value
    q20: Optional[str] = None
    user_signature: str  # Unique fingerprint from client
    user_agent: Optional[str] = None


class SurveyResponseAPI(BaseModel):
    status: str
    response_id: int
    answers_saved: int
    duplicate_detected: bool = False


def verify_admin_key(request: Request) -> bool:
    """Verify admin API key from request header"""
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return False
    token = auth_header.split(" ")[1]
    return token == Settings.ADMIN_API_KEY


# ==============================
# HELPER FUNCTIONS
# ==============================

def check_duplicate_submission(db, user_signature: str) -> bool:
    """Check if user has already submitted within the last 24 hours"""
    cutoff_time = datetime.utcnow() - timedelta(hours=24)
    existing = db.query(Response).filter(
        Response.user_signature == user_signature,
        Response.submitted_at > cutoff_time,
        Response.is_duplicate == False
    ).first()
    return existing is not None


def flatten_response(payload: SurveyResponse, response_id: int):
    """Convert survey response to individual answers"""
    rows = []
    data = payload.dict(exclude={"user_signature", "user_agent"})

    for question_id, value in data.items():
        # MULTI-SELECT
        if isinstance(value, list):
            for v in value:
                rows.append(
                    Answer(
                        response_id=response_id,
                        question_id=question_id,
                        answer_value=str(v)
                    )
                )
        # SINGLE VALUE / TEXT
        elif value is not None:
            rows.append(
                Answer(
                    response_id=response_id,
                    question_id=question_id,
                    answer_value=str(value)
                )
            )

    return rows


# ==============================
# API ENDPOINTS
# ==============================

@app.post("/submit-survey", response_model=SurveyResponseAPI)
def submit_survey(request: Request, payload: SurveyResponse):
    """
    Submit survey response with duplicate detection and rate limiting.
    
    - Rate limit: Configurable per hour per IP
    - Duplicate detection: Checks if same user (via signature) submitted in last 24h
    - User signature must be included (generated on client)
    """
    # Get client IP address
    client_ip = request.client.host if request.client else "unknown"
    logger.debug(f"Survey submission from IP: {client_ip}")
    
    # Check rate limit
    if not rate_limiter.is_allowed(client_ip):
        logger.warning(f"Rate limit exceeded for IP: {client_ip}")
        raise HTTPException(
            status_code=429,
            detail="Too many requests. Please try again later."
        )
    
    db = SessionLocal()
    
    try:
        # Validate user signature format
        if not payload.user_signature or len(payload.user_signature) < 32:
            logger.warning(f"Invalid user signature from IP: {client_ip}")
            raise HTTPException(
                status_code=400,
                detail="Invalid request format"
            )

        # Check for duplicate submission
        is_duplicate = check_duplicate_submission(db, payload.user_signature)
        
        if is_duplicate:
            logger.info(f"Duplicate submission detected for user from IP: {client_ip}")
            raise HTTPException(
                status_code=409,
                detail="Duplicate submission detected."
            )

        # Create response entry with user signature
        response = Response(
            user_signature=payload.user_signature,
            ip_address=client_ip,
            user_agent=payload.user_agent,
            is_duplicate=False
        )
        db.add(response)
        db.flush()  # Get the ID without committing yet
        response_id = response.id

        # Flatten answers
        rows = flatten_response(payload, response_id)
        
        if not rows:
            db.rollback()
            logger.warning(f"No answers provided from IP: {client_ip}")
            raise HTTPException(
                status_code=400,
                detail="Invalid request format"
            )

        # Bulk insert answers
        db.bulk_save_objects(rows)
        db.commit()
        logger.info(f"Survey submitted successfully. Response ID: {response_id}, Answers: {len(rows)}")

        return SurveyResponseAPI(
            status="success",
            response_id=response_id,
            answers_saved=len(rows),
            duplicate_detected=False
        )

    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error processing survey submission: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="An error occurred processing your submission"
        )
    finally:
        db.close()


@app.get("/health")
def health_check():
    """Health check endpoint"""
    logger.debug("Health check requested")
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat()
    }


@app.get("/stats")
def get_stats(request: Request):
    """Get survey statistics (admin endpoint - requires API key authentication)"""
    # Verify admin API key
    if not verify_admin_key(request):
        logger.warning(f"Unauthorized stats access attempt from IP: {request.client.host}")
        raise HTTPException(
            status_code=401,
            detail="Unauthorized"
        )
    
    logger.info(f"Stats requested from authorized admin")
    db = SessionLocal()
    try:
        total_responses = db.query(Response).count()
        duplicate_attempts = db.query(Response).filter(Response.is_duplicate == True).count()
        last_24h = db.query(Response).filter(
            Response.submitted_at > datetime.utcnow() - timedelta(hours=24)
        ).count()
        
        logger.debug(f"Stats retrieved - Total: {total_responses}, Duplicates: {duplicate_attempts}, Last 24h: {last_24h}")
        return {
            "total_responses": total_responses,
            "duplicate_attempts": duplicate_attempts,
            "last_24h": last_24h,
            "timestamp": datetime.utcnow().isoformat()
        }
    finally:
        db.close()