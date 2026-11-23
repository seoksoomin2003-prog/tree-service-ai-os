import pytest
import os
import subprocess
from app.db.session import SessionLocal
from app.models.domain import Tenant, Job, Client

def test_backup_restore_pipeline():
    # 1. Verify DB connection
    db = SessionLocal()
    
    # 2. Add test data
    tenant = Tenant(name="Backup Test Tenant", subdomain="backup-test", status="active")
    db.add(tenant)
    db.commit()
    db.refresh(tenant)
    
    client_obj = Client(tenant_id=tenant.id, name="Test Customer", email="test@backup.com")
    db.add(client_obj)
    db.commit()
    db.refresh(client_obj)
    
    job = Job(
        tenant_id=tenant.id,
        client_id=client_obj.id,
        title="Emergency Oak Removal",
        status="pending",
        location="Backyard"
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    job_id = job.id
    client_id = client_obj.id
    tenant_id = tenant.id
    db.close()
    
    # 3. Locate scripts path dynamically
    backup_script = "/app/operations/backup/backup_db.sh"
    restore_script = "/app/operations/backup/restore_db.sh"
    
    # Setup test environment variables
    env = os.environ.copy()
    env["DB_HOST"] = "db"
    env["DB_USER"] = "postgres"
    env["DB_PASSWORD"] = "postgrespassword"
    env["DB_NAME"] = "arborai"
    env["BACKUP_DIR"] = "/tmp/backups"
    
    # Run backup script
    res_backup = subprocess.run(["bash", backup_script], env=env, capture_output=True, text=True)
    assert res_backup.returncode == 0, f"Backup script failed: {res_backup.stderr}\nSTDOUT: {res_backup.stdout}"
    
    # Parse backup file path from stdout
    backup_file_path = None
    for line in res_backup.stdout.split("\n"):
        if "Database backup created successfully" in line:
            backup_file_path = line.split(": ")[-1].strip()
            
    assert backup_file_path is not None
    assert os.path.exists(backup_file_path)
    
    # 4. Mutate DB state
    db = SessionLocal()
    job_db = db.query(Job).filter(Job.id == job_id).first()
    job_db.title = "MUTATED TITLE"
    db.commit()
    db.close()
    
    # 5. Run restore script
    res_restore = subprocess.run(["bash", restore_script, backup_file_path], env=env, capture_output=True, text=True)
    assert res_restore.returncode == 0, f"Restore script failed: {res_restore.stderr}\nSTDOUT: {res_restore.stdout}"
    
    # 6. Verify DB state is restored back to the original version
    db = SessionLocal()
    job_restored = db.query(Job).filter(Job.id == job_id).first()
    assert job_restored.title == "Emergency Oak Removal"
    
    client_restored = db.query(Client).filter(Client.id == client_id).first()
    tenant_restored = db.query(Tenant).filter(Tenant.id == tenant_id).first()
    
    # Clean up test tenant and child records
    from app.models.domain import AuditLog
    
    db.delete(job_restored)
    db.commit()
    
    db.delete(client_restored)
    db.commit()
    
    db.query(AuditLog).filter(AuditLog.tenant_id == tenant_id).delete()
    db.commit()
    
    db.delete(tenant_restored)
    db.commit()
    db.close()
    
    # Clean up files
    os.remove(backup_file_path)
    if os.path.exists(backup_file_path + ".sha256"):
        os.remove(backup_file_path + ".sha256")
