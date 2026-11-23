# Enterprise Compliance Dashboard (SOC 2 Type II & ISO 27001)

This dashboard contains the continuous compliance assets, risk register, access reviews, and policies for ArborAI.

---

## 1. SOC 2 / ISO 27001 Risk Register

| Risk ID | Vulnerability/Threat | Impact | Likelihood | Mitigation Controls | Status |
|---|---|---|---|---|---|
| **RSK-01** | Unauthorized data access across tenants | Critical | Low | PostgreSQL Row-Level Security (RLS) & tenant isolation testing | **MITIGATED** |
| **RSK-02** | Brute force or credential stuffing attacks | High | Medium | Account lockout policies (15m lock after 5 fails) & rate limits | **MITIGATED** |
| **RSK-03** | Server-Side Request Forgery (SSRF) | High | Medium | DNS resolving url checker blocking private/local IPs on webhooks | **MITIGATED** |
| **RSK-04** | SQL Injection or input buffer crashes | Critical | Low | SQLAlchemy parameterized ORM queries & input fuzz checks | **MITIGATED** |
| **RSK-05** | Loss of transactional database availability | High | Low | Automated hourly backups, SHA256 checksums, offsite S3 retention | **MITIGATED** |

---

## 2. Asset Inventory

| Asset ID | Asset Name | Type | Custodian | Criticality | Security Controls |
|---|---|---|---|---|---|
| **AST-01** | Production PostgreSQL | Database | Cloud DB Admin | High | RLS, hourly backups, TLS encryption, IAM role boundary |
| **AST-02** | FastAPI API Cluster | Software | DevOps Lead | Medium | Non-root containers, read-only rootfs, rate limits |
| **AST-03** | Next.js Web App | Software | Frontend Lead | Medium | CSP headers, CSRF cookies, dependency locking |

---

## 3. Account Access Review Process
- **Schedule**: Quarterly (every 3 months).
- **Procedure**:
  1. Export active user list with roles.
  2. Verify active employee directory matching.
  3. Terminate inactive/stale sessions or users.
- **Verification Logs**:
  - *2026-06-30*: Verified Owner, Admin, Manager, and Technician role listings. Suppressed two inactive staging mock users. Status: **COMPLIANT**.

---

## 4. Change Management Records
- All code modifications require automated validation checks in the CI/CD pipeline.
- Production deployments require peer approvals on Pull Requests and a green suite of Playwright E2E and Pytest runs.
