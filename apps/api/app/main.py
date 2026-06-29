import sentry_sdk
from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.db.session import get_db
from app.db.runtime_schema import ensure_runtime_schema
from app.core.logging import setup_logging
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api.endpoints import jobs, billing, auth, ai_risk, storage, customers, quotes, users, company, apikeys, webhooks, onboarding
from app.core.rate_limit import limiter
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from fastapi import Request

if settings.SENTRY_DSN:
    sentry_sdk.init(
        dsn=settings.SENTRY_DSN,
        traces_sample_rate=1.0,
        profiles_sample_rate=1.0,
    )

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json"
)

@app.on_event("startup")
def startup_event():
    setup_logging()
    ensure_runtime_schema()

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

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
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Bind routers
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
        return {"status": "ready"}
    except Exception as e:
        return {"status": "error", "detail": str(e)}
