"""PostgreSQL row-level security: the database itself must keep tenants apart,
even for a query that forgets its tenant filter."""
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.core import security
from app.db import rls
from app.db.session import ScopedSession, SessionLocal, engine, set_tenant_context, system_scope
from app.models.domain import APIKey, Client, CustomerNote, Job, Tenant, User, UserSession
from tests.test_owasp_remediations import clean_db

pytestmark = pytest.mark.skipif(
    not rls.rls_enforced(engine),
    reason="DATABASE_URL role is a superuser / BYPASSRLS, so PostgreSQL does not enforce RLS here",
)


@pytest.fixture
def tenants():
    db = SessionLocal()
    clean_db(db)
    out = {}
    for key in ("a", "b"):
        tenant = Tenant(name=f"RLS {key}", subdomain=f"rls-{key}-{uuid4()}", status="active")
        db.add(tenant)
        db.commit()
        user = User(tenant_id=tenant.id, email=f"rls-{key}-{uuid4()}@example.com",
                    hashed_password=security.get_password_hash("StrongPassword!123"), role="Admin", is_active=True)
        customer = Client(tenant_id=tenant.id, name=f"Customer {key}", email=f"{key}@example.com")
        db.add_all([user, customer])
        db.commit()
        db.add(Job(tenant_id=tenant.id, client_id=customer.id, title=f"Job {key}"))
        db.add(CustomerNote(tenant_id=tenant.id, client_id=customer.id, note=f"note {key}"))
        db.add(UserSession(user_id=user.id, token=f"tok-{uuid4()}", expires_at="2099-01-01T00:00:00Z", is_active=True))
        db.commit()
        out[key] = {"tenant_id": tenant.id, "user_id": user.id, "customer_id": customer.id}
    db.close()
    return out


def scoped(tenant_id=None):
    db = ScopedSession()
    if tenant_id:
        set_tenant_context(db, tenant_id)
    return db


def test_runtime_role_is_subject_to_rls():
    with engine.connect() as connection:
        row = connection.execute(text(
            "SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user")).one()
    assert row == (False, False)


def test_session_without_tenant_sees_nothing(tenants):
    db = scoped()
    try:
        for model in (Tenant, User, Client, Job, CustomerNote, UserSession):
            assert db.query(model).count() == 0, model.__name__
    finally:
        db.close()


def test_raw_connection_without_context_sees_nothing(tenants):
    with engine.connect() as connection:
        assert connection.execute(text("SELECT count(*) FROM clients")).scalar() == 0
        assert connection.execute(text("SELECT count(*) FROM users")).scalar() == 0


def test_unfiltered_queries_only_return_own_tenant(tenants):
    a, b = tenants["a"], tenants["b"]
    db = scoped(a["tenant_id"])
    try:
        # No tenant filter in any of these queries.
        assert {c.tenant_id for c in db.query(Client).all()} == {a["tenant_id"]}
        assert {j.tenant_id for j in db.query(Job).all()} == {a["tenant_id"]}
        assert {n.tenant_id for n in db.query(CustomerNote).all()} == {a["tenant_id"]}
        assert [t.id for t in db.query(Tenant).all()] == [a["tenant_id"]]
        assert [u.id for u in db.query(User).all()] == [a["user_id"]]
        assert [s.user_id for s in db.query(UserSession).all()] == [a["user_id"]]
        assert db.query(Client).filter(Client.id == b["customer_id"]).first() is None
        assert db.execute(text("SELECT count(*) FROM clients")).scalar() == 1
    finally:
        db.close()


def test_scope_survives_commit(tenants):
    a = tenants["a"]
    db = scoped(a["tenant_id"])
    try:
        db.add(Client(tenant_id=a["tenant_id"], name="New", email="new@example.com"))
        db.commit()  # the tenant setting is transaction-local and must be re-applied
        assert {c.tenant_id for c in db.query(Client).all()} == {a["tenant_id"]}
        assert db.query(Client).count() == 2
    finally:
        db.close()


def test_cannot_write_into_another_tenant(tenants):
    a, b = tenants["a"], tenants["b"]
    db = scoped(a["tenant_id"])
    try:
        db.add(Client(tenant_id=b["tenant_id"], name="Planted", email="planted@example.com"))
        with pytest.raises(DBAPIError) as error:
            db.commit()
        assert "row-level security" in str(error.value)
        db.rollback()

        db.add(APIKey(tenant_id=b["tenant_id"], name="k", key_hash="h"))
        with pytest.raises(DBAPIError):
            db.commit()
        db.rollback()

        assert db.execute(text("UPDATE clients SET name = 'hijacked'")).rowcount == 1  # own row only
        assert db.execute(text("DELETE FROM clients WHERE id = :id"), {"id": str(b["customer_id"])}).rowcount == 0
        db.rollback()
    finally:
        db.close()
    check = SessionLocal()
    assert check.query(Client).filter(Client.id == b["customer_id"]).first().name == "Customer b"
    check.close()


def test_scope_does_not_leak_through_the_connection_pool(tenants):
    for _ in range(8):
        db = scoped(tenants["a"]["tenant_id"])
        assert db.query(Client).count() == 1
        db.close()
        fresh = scoped()
        assert fresh.query(Client).count() == 0
        fresh.close()
        system = SessionLocal()
        assert system.query(Client).count() == 2
        system.close()


def test_system_scope_is_temporary(tenants):
    db = scoped(tenants["a"]["tenant_id"])
    try:
        assert db.query(User).count() == 1
        with system_scope(db):
            assert db.query(User).count() == 2
        assert db.query(User).count() == 1
        with system_scope(db):
            db.commit()
            assert db.query(User).count() == 2
        assert db.query(User).count() == 1
    finally:
        db.close()


def test_every_table_has_a_forced_policy():
    with engine.connect() as connection:
        missing = connection.execute(text(
            "SELECT c.relname FROM pg_class c WHERE c.relkind = 'r' "
            "AND c.relnamespace = 'public'::regnamespace AND c.relname <> 'alembic_version' "
            "AND (NOT c.relrowsecurity OR NOT c.relforcerowsecurity "
            "     OR NOT EXISTS (SELECT 1 FROM pg_policy p WHERE p.polrelid = c.oid))"
        )).scalars().all()
    assert missing == []
