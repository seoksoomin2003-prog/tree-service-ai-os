# Disaster Recovery (DR) Plan & Policy

This document defines the Disaster Recovery procedures, business continuity controls, Recovery Time Objective (RTO), and Recovery Point Objective (RPO) for ArborAI.

---

## 1. Objectives & Metrics

- **Recovery Point Objective (RPO)**: **< 1 hour**. Backups are scheduled hourly. In a disaster state, maximum data loss must not exceed 1 hour.
- **Recovery Time Objective (RTO)**: **< 4 hours**. Full application restoration and routing validation must be completed within 4 hours of a declared incident.

---

## 2. Backup Schedules & Lifecycle

- **Logical Backups**: Managed via logical exports (`pg_dump`) executed hourly.
- **Verification**: Backups automatically compute a SHA256 checksum immediately after creation.
- **Retention Policy**:
  - Hourly backups retained for 48 hours.
  - Daily backups retained for 30 days.
  - Monthly backups retained for 1 year.
- **Storage Isolation**: Encrypted backup archives are synced to offsite cloud objects (AWS S3) in a separate region under strict IAM write-once-read-many (WORM) policies.

---

## 3. Incident Declaration & Recovery Procedure

When a catastrophic database corruption, server failure, or regional outage occurs:
1. **Declare Incident**: Trigger the Incident Response workflow and escalate to DR status.
2. **Provision Infrastructure**: Stand up a fresh secondary API/DB node in the backup region.
3. **Fetch Backup**: Retrieve the latest offsite backup archive and verify its SHA256 hash.
4. **Restore Database**: Execute `./restore_db.sh <backup_file_path>`.
5. **Verify Connections**: Query health checks `/health` and verify the `/ready` database check responds with `ready`.
6. **DNS Failover**: Update Route 53 or Cloudflare ingress routes to point to the restored deployment cluster.
7. **Post-Failover Audit**: Review user access logs and tenant metrics to confirm zero transactions were compromised.
