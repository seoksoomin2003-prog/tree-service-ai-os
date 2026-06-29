from sqlalchemy import text

from app.db.session import engine


def ensure_runtime_schema() -> None:
    statements = [
        "ALTER TABLE tenants ADD COLUMN IF NOT EXISTS country VARCHAR",
        "ALTER TABLE tenants ADD COLUMN IF NOT EXISTS onboarding_complete BOOLEAN DEFAULT false",
        "UPDATE tenants SET onboarding_complete = false WHERE onboarding_complete IS NULL",
        "ALTER TABLE tenants ALTER COLUMN onboarding_complete SET DEFAULT false",
    ]

    with engine.begin() as connection:
        for statement in statements:
            connection.execute(text(statement))
