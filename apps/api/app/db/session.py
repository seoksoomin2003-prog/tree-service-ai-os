from contextlib import contextmanager
from typing import Optional
from uuid import UUID

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

# Runtime connection. Should be a role that is subject to row-level security.
engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)

# Schema owner connection, used for migrations and startup schema maintenance only.
migration_engine = (
    create_engine(settings.MIGRATION_DATABASE_URL, pool_pre_ping=True)
    if settings.MIGRATION_DATABASE_URL and settings.MIGRATION_DATABASE_URL != settings.DATABASE_URL
    else engine
)

_RLS_BYPASS = "rls_bypass"
_TENANT_ID = "tenant_id"

# System sessions: scripts, seeding, tests and code that must look across tenants
# before a tenant is known. They see every row.
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, info={_RLS_BYPASS: True})

# Request sessions: see nothing until a tenant is set, then only that tenant.
ScopedSession = sessionmaker(autocommit=False, autoflush=False, bind=engine, info={_RLS_BYPASS: False})

_SET_CONTEXT = text(
    "SELECT set_config('app.rls_bypass', :bypass, true), "
    "set_config('app.current_tenant_id', :tenant, true)"
)


def _context_params(session: Session) -> dict:
    tenant = session.info.get(_TENANT_ID)
    return {
        "bypass": "on" if session.info.get(_RLS_BYPASS) else "off",
        "tenant": str(tenant) if tenant else "",
    }


@event.listens_for(Session, "after_begin")
def _apply_rls_context(session: Session, transaction, connection) -> None:
    # The settings are transaction-local, so they are re-applied whenever the
    # session starts a new transaction (for example after each commit) and can
    # never leak to another request through the connection pool.
    if connection.dialect.name == "postgresql":
        connection.execute(_SET_CONTEXT, _context_params(session))


def _refresh_context(session: Session) -> None:
    if session.in_transaction() and session.get_bind().dialect.name == "postgresql":
        session.execute(_SET_CONTEXT, _context_params(session))


def set_tenant_context(session: Session, tenant_id: Optional[UUID]) -> None:
    """Limit a session to one tenant's rows (when it is not a system session)."""
    session.info[_TENANT_ID] = tenant_id
    _refresh_context(session)


@contextmanager
def system_scope(session: Session):
    """Temporarily let a request session see across tenants.

    For the few checks that are global by nature, such as "is this email or
    subdomain already taken". Keep the block as small as possible.
    """
    previous = session.info.get(_RLS_BYPASS, False)
    session.info[_RLS_BYPASS] = True
    _refresh_context(session)
    try:
        yield session
    finally:
        session.info[_RLS_BYPASS] = previous
        _refresh_context(session)


def get_db():
    """Database session for an authenticated request, scoped by get_current_user."""
    db = ScopedSession()
    try:
        yield db
    finally:
        db.close()


def get_system_db():
    """Unscoped session for endpoints that run before any tenant is known
    (login, token refresh, password reset, signed webhooks)."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
