import sentry_sdk
from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.db.session import get_db, engine
from app.db.rls import rls_enforced
from app.db.runtime_schema import ensure_runtime_schema
from app.core.logging import setup_logging
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api.endpoints import jobs, billing, auth, ai_risk, storage, customers, quotes, users, company, apikeys, webhooks, onboarding
from app.core.rate_limit import limiter
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from fastapi import Request
from app.operations.incident import incident_workflow
from app.operations.monitoring.logging_middleware import StructuredLoggingMiddleware
from app.operations.monitoring.metrics import router as metrics_router

if settings.SENTRY_DSN:
    sentry_sdk.init(
        dsn=settings.SENTRY_DSN,
        traces_sample_rate=1.0,
        profiles_sample_rate=1.0,
    )

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=None if settings.ENVIRONMENT == "production" else f"{settings.API_V1_STR}/openapi.json",
    docs_url=None if settings.ENVIRONMENT == "production" else "/docs",
    redoc_url=None if settings.ENVIRONMENT == "production" else "/redoc",
)

app.add_middleware(StructuredLoggingMiddleware)

# Maintenance Mode Middleware
@app.middleware("http")
async def check_maintenance_mode(request: Request, call_next):
    from app.operations.incident.incident_workflow import MAINTENANCE_MODE
    from fastapi.responses import JSONResponse
    path = request.url.path
    is_excluded = any(p in path for p in ["/metrics", "/health", "/ready", "/incident/maintenance", "/docs", "/redoc"])
    
    if MAINTENANCE_MODE and not is_excluded:
        return JSONResponse(
            status_code=503,
            content={"error": "Service Unavailable", "detail": "The server is temporarily in maintenance mode. Please try again later."}
        )
    return await call_next(request)

@app.on_event("startup")
def startup_event():
    setup_logging()
    ensure_runtime_schema()

from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi import HTTPException
import logging

app.state.limiter = limiter

@app.exception_handler(RateLimitExceeded)
async def custom_rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse(
        status_code=429,
        content={"error": "Too Many Requests", "detail": "Rate limit exceeded. Please try again later."}
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={"error": "Unprocessable Entity", "detail": "Validation error in request payload", "errors": exc.errors()}
    )

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": "HTTP Error", "detail": exc.detail}
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    logger = logging.getLogger("app")
    logger.exception("Unhandled Exception occurred")
    origin = request.headers.get("origin") or "*"
    headers = {
        "Access-Control-Allow-Origin": origin,
        "Access-Control-Allow-Credentials": "true"
    }
    return JSONResponse(
        status_code=500,
        content={"error": "Internal Server Error", "detail": str(exc)},
        headers=headers
    )

# Security Headers Middleware
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = "default-src 'self'"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response

# CORS Setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_origin_regex=r"https?://.*",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Bind routers
app.include_router(incident_workflow.router, prefix=f"{settings.API_V1_STR}/incident", tags=["Incident Response"])
app.include_router(metrics_router, prefix=settings.API_V1_STR, tags=["Observability"])
app.include_router(auth.router, prefix=settings.API_V1_STR, tags=["Authentication"])
app.include_router(users.router, prefix=f"{settings.API_V1_STR}/users", tags=["Users"])
app.include_router(customers.router, prefix=f"{settings.API_V1_STR}/customers", tags=["Customers"])
app.include_router(quotes.router, prefix=f"{settings.API_V1_STR}/quotes", tags=["Quotes"])
app.include_router(jobs.router, prefix=f"{settings.API_V1_STR}/jobs", tags=["Jobs"])
app.include_router(billing.router, prefix=f"{settings.API_V1_STR}/billing", tags=["Billing"])
app.include_router(ai_risk.router, prefix=f"{settings.API_V1_STR}/ai", tags=["AI Risk Engine"])
app.include_router(company.router, prefix=f"{settings.API_V1_STR}/company", tags=["Company Settings"])
app.include_router(onboarding.router, prefix=f"{settings.API_V1_STR}/onboarding", tags=["Onboarding"])
app.include_router(apikeys.router, prefix=f"{settings.API_V1_STR}/settings/api-keys", tags=["API Keys"])
app.include_router(webhooks.router, prefix=f"{settings.API_V1_STR}/settings/webhooks", tags=["Webhooks"])
app.include_router(storage.router, prefix=f"{settings.API_V1_STR}/storage", tags=["Storage"])

@app.get("/")
def read_root():
    return {"message": "Welcome to the ArborAI API service"}

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.get("/ready")
def ready_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ready", "rls_enforced": rls_enforced(engine)}
    except Exception as e:
        return {"status": "error", "detail": str(e)}
