# Backup & Recovery Runbook

This document outlines the backup strategies, recovery runbooks, and disaster recovery procedures for ArborAI to ensure data integrity and business continuity in production.

## 1. Backup Strategy

### PostgreSQL Database
ArborAI relies on PostgreSQL (managed via Supabase or AWS RDS in production). 
- **Automated Backups:** Daily automated snapshots must be enabled with a retention period of 30 days.
- **Point-In-Time Recovery (PITR):** PITR must be enabled, allowing the database to be restored to any specific second within the last 7 days.
- **Manual Backups:** Before running major database migrations (via Alembic), a manual snapshot must be triggered.

### File Storage (Supabase Storage)
- **Bucket Replication:** The `arborai-uploads` bucket must have cross-region replication enabled if supported by the provider, or a nightly cron job must sync the bucket to a cold storage S3 bucket for disaster recovery.

## 2. Database Recovery Runbook

### Scenario A: Accidental Data Deletion or Corruption
If a tenant's data is corrupted or accidentally deleted due to an application bug:
1. Do not overwrite the current production database immediately.
2. Spin up a temporary database instance from the closest Point-In-Time Recovery (PITR) snapshot before the corruption occurred.
3. Connect to the temporary database and extract the specific missing/corrupted records using `pg_dump` or `COPY`.
4. Restore the extracted records to the live production database.
5. Terminate the temporary database instance.

### Scenario B: Complete Database Failure
If the entire primary database instance becomes unreachable or unrecoverable:
1. Promote the read-replica to primary (if using a multi-AZ setup).
2. If no replica is available, trigger a full restore from the latest automated snapshot to a new instance.
3. Update the `DATABASE_URL` secret in the deployment environment (e.g., AWS Secrets Manager, GitHub Actions, Vercel) with the new database endpoint.
4. Restart the FastAPI backend services.

## 3. Disaster Recovery Procedures

In the event of a catastrophic regional failure (e.g., AWS `us-east-1` goes completely offline):
1. **Declare Incident:** Update the status page.
2. **Infrastructure Provisioning:** Trigger the Terraform/Pulumi scripts (or manual deployment) to spin up the VPC, ECS clusters, and RDS instances in the secondary region (e.g., `us-west-2`).
3. **Database Restore:** Restore the database from cross-region snapshots.
4. **Deploy Application:** Run the GitHub Actions CI/CD pipeline, pointing the target region to `us-west-2`.
5. **DNS Switch:** Update the Route53 DNS records to point `api.arborai.com` and `arborai.com` to the new region's load balancers.
6. **Verify:** Run the automated E2E validation sprint against the new production environment.

## 4. Data Retention Policy
- **Active Subscriptions:** Data is retained indefinitely while a subscription is active.
- **Cancelled Subscriptions:** Data is retained for 90 days after cancellation, after which PII (Personally Identifiable Information) must be anonymized, and tenant-specific records (quotes, jobs, photos) are permanently deleted.
- **Backups:** Database snapshots are retained for 30 days. Log data (Sentry/Datadog) is retained for 14 days.
