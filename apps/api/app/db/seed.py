import uuid
from sqlalchemy.orm import Session
from app.db.session import SessionLocal
from app.models.domain import Tenant, User, Client, Job, AuditLog
from app.core.security import get_password_hash
import datetime

def seed_database():
    db = SessionLocal()
    try:
        # Check if tenant exists already
        existing_tenant = db.query(Tenant).filter(Tenant.subdomain == "apex").first()
        if existing_tenant:
            print("Database already seeded.")
            return

        print("Seeding database with 2 years of Apex Tree Care history...")

        # 1. Create Tenant
        tenant_id = uuid.uuid4()
        tenant = Tenant(
            id=tenant_id,
            name="Apex Tree Care Inc.",
            subdomain="apex",
            status="active",
            created_at=datetime.datetime.utcnow() - datetime.timedelta(days=730)
        )
        db.add(tenant)
        db.commit()

        # 2. Create Users
        admin_user = User(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            email="admin@apextreecare.com",
            hashed_password=get_password_hash("password123"),
            role="Admin",
            is_active=True,
            created_at=datetime.datetime.utcnow() - datetime.timedelta(days=730)
        )
        tech_user = User(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            email="tech@apextreecare.com",
            hashed_password=get_password_hash("password123"),
            role="Technician",
            is_active=True,
            created_at=datetime.datetime.utcnow() - datetime.timedelta(days=730)
        )
        db.add(admin_user)
        db.add(tech_user)
        db.commit()

        # 3. Create Clients
        client_1 = Client(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            name="Sarah Connor",
            email="sarah@example.com",
            created_at=datetime.datetime.utcnow() - datetime.timedelta(days=365)
        )
        client_2 = Client(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            name="John Miller",
            email="john@example.com",
            created_at=datetime.datetime.utcnow() - datetime.timedelta(days=180)
        )
        db.add(client_1)
        db.add(client_2)
        db.commit()

        # 4. Create Jobs
        job_1 = Job(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            client_id=client_1.id,
            title="Oak Tree Pruning & Canopy Trimming",
            status="Completed",
            created_at=datetime.datetime.utcnow() - datetime.timedelta(days=30)
        )
        job_2 = Job(
            id=uuid.uuid4(),
            tenant_id=tenant_id,
            client_id=client_2.id,
            title="Dead Ash Removal",
            status="scheduled",
            created_at=datetime.datetime.utcnow() - datetime.timedelta(days=5)
        )
        db.add(job_1)
        db.add(job_2)
        db.commit()

        print("Seeding complete successfully!")
    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
