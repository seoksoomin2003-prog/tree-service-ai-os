"""Row-level security: policies, the runtime database role, and enforcement checks.

Tenant isolation is enforced twice: by the tenant filters in the application
code and, independently, by PostgreSQL. The database side only works when the
application connects as a role that is neither a superuser nor BYPASSRLS, so
the runtime role (DATABASE_URL) is kept separate from the role that owns the
schema and runs migrations (MIGRATION_DATABASE_URL).

Each transaction tells the database who it is acting for through two settings
(see app.db.session):

  app.current_tenant_id  the tenant whose rows are visible
  app.rls_bypass         'on' only for system work that legitimately spans
                         tenants (login, token refresh, webhooks, seeding)

With neither set, a query sees no tenant data at all.
"""
import logging

from sqlalchemy import text
from sqlalchemy.engine import Connection, Engine, make_url

logger = logging.getLogger("app.rls")

# Rebuilds the policy on every table in the public schema. Idempotent, and safe
# to run from several workers at once (serialized by the advisory lock).
# Any other policy on these tables is replaced.
POLICY_SQL = """
CREATE OR REPLACE FUNCTION get_current_tenant_id()
RETURNS UUID AS $fn$
BEGIN
    RETURN NULLIF(current_setting('app.current_tenant_id', true), '')::uuid;
EXCEPTION WHEN OTHERS THEN
    RETURN NULL;
END;
$fn$ LANGUAGE plpgsql STABLE;

CREATE OR REPLACE FUNCTION app_rls_bypass()
RETURNS BOOLEAN AS $fn$
    SELECT COALESCE(current_setting('app.rls_bypass', true), '') = 'on';
$fn$ LANGUAGE sql STABLE;

DO $rls$
DECLARE
    t RECORD;
    p RECORD;
    rule TEXT;
BEGIN
    PERFORM pg_advisory_xact_lock(873201);

    FOR t IN
        SELECT c.oid, c.relname,
               EXISTS (SELECT 1 FROM pg_attribute a WHERE a.attrelid = c.oid
                       AND a.attname = 'tenant_id' AND NOT a.attisdropped) AS has_tenant,
               EXISTS (SELECT 1 FROM pg_attribute a WHERE a.attrelid = c.oid
                       AND a.attname = 'user_id' AND NOT a.attisdropped) AS has_user
        FROM pg_class c
        WHERE c.relkind = 'r'
          AND c.relnamespace = 'public'::regnamespace
          AND c.relname <> 'alembic_version'
    LOOP
        IF t.relname = 'tenants' THEN
            rule := 'id = get_current_tenant_id()';
        ELSIF t.has_tenant THEN
            rule := 'tenant_id = get_current_tenant_id()';
        ELSIF t.has_user THEN
            -- Rows that hang off a user (sessions, backup codes, ...) follow that
            -- user's visibility, which the policy on users already limits.
            rule := format('EXISTS (SELECT 1 FROM users u WHERE u.id = %I.user_id)', t.relname);
        ELSE
            -- No tenant link at all: system work only.
            rule := 'false';
        END IF;

        FOR p IN SELECT polname FROM pg_policy WHERE polrelid = t.oid LOOP
            EXECUTE format('DROP POLICY %I ON %I', p.polname, t.relname);
        END LOOP;

        EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t.relname);
        EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t.relname);
        EXECUTE format(
            'CREATE POLICY tenant_isolation ON %I FOR ALL '
            'USING (app_rls_bypass() OR %s) WITH CHECK (app_rls_bypass() OR %s)',
            t.relname, rule, rule
        );
    END LOOP;
END
$rls$;
"""


def apply_policies(connection: Connection) -> None:
    connection.execute(text(POLICY_SQL))


def provision_app_role(connection: Connection, app_url: str) -> None:
    """Create or update the runtime role named in DATABASE_URL and grant it data access.

    Runs on the migration connection. Does nothing when the runtime URL uses the
    same role as the migration URL.
    """
    url = make_url(app_url)
    role, password = url.username, url.password
    current = connection.execute(text("SELECT current_user")).scalar()
    if not role or role == current:
        return

    exists = connection.execute(
        text("SELECT 1 FROM pg_roles WHERE rolname = :r"), {"r": role}
    ).scalar()
    if exists:
        ddl = "SELECT format('ALTER ROLE %I LOGIN NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE"
    else:
        ddl = "SELECT format('CREATE ROLE %I LOGIN NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE"
    if password:
        statement = connection.execute(text(ddl + " PASSWORD %L', :r, :p)"), {"r": role, "p": password}).scalar()
    else:
        statement = connection.execute(text(ddl + "', :r)"), {"r": role}).scalar()
    connection.execute(text(statement))

    for template in (
        "GRANT USAGE ON SCHEMA public TO %I",
        "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO %I",
        "GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO %I",
        "ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO %I",
        "ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO %I",
    ):
        statement = connection.execute(text("SELECT format(:t, :r)"), {"t": template, "r": role}).scalar()
        connection.execute(text(statement))


def rls_enforced(engine: Engine) -> bool:
    """True when the runtime role is actually subject to row-level security."""
    with engine.connect() as connection:
        exempt = connection.execute(text(
            "SELECT rolsuper OR rolbypassrls FROM pg_roles WHERE rolname = current_user"
        )).scalar()
        unprotected = connection.execute(text(
            "SELECT count(*) FROM pg_class WHERE relkind = 'r' "
            "AND relnamespace = 'public'::regnamespace AND relname <> 'alembic_version' "
            "AND NOT (relrowsecurity AND relforcerowsecurity)"
        )).scalar()
    return not exempt and unprotected == 0
