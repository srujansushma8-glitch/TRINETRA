# TRINETRA – Production Readiness & Security Checklist

This checklist verifies all operational, cryptographic, and access-control gates for deploying TRINETRA to **Render (Backend + PostgreSQL)** and **Vercel (Frontend)** while maintaining the GitHub repository as **PUBLIC** for open-source portfolio demonstration.

---

## 1. Secrets & Credentials Gate (Public Repository Hardening)
- [x] **Repository Visibility**: Confirmed **PUBLIC** for portfolio display.
- [x] **Zero Active Secrets in Tracking**: `.env` is permanently excluded and untracked (`git ls-files` contains zero `.env` or database files).
- [x] **Environment Template**: `.env.example` contains only non-sensitive placeholder configurations.
- [ ] **Secret Key Rotation**: Cryptographically unguessable 64-char `SECRET_KEY` configured exclusively in Render dashboard (`Render generateValue: true` or `python -c "import secrets; print(secrets.token_hex(32))"`). Never committed to Git.
- [ ] **Database Credentials**: Managed PostgreSQL credentials injected dynamically via Render environment variables (`DATABASE_URL`).
- [ ] **Legacy Secrets Invalidation**: Any keys previously present in commit `f4b4cb2` (e.g. historical `SECRET_KEY`, `NEO4J_PASSWORD`) are rotated in external cloud providers.
- [ ] **Git History Scrubbing Plan**: Safe, non-destructive `git-filter-repo` plan documented in `GIT_SECRETS_REMEDIATION.md` (awaiting explicit user approval before force-push).

## 2. Authentication & Access Control Gate
- [x] **Production Demo Accounts Disabled**: Automatic creation of demo users (`investigator123`, `admin123`) is strictly disabled when `ENVIRONMENT=production`.
- [x] **Initial Administrator Provisioning**: CLI tool `backend/scripts/create_admin.py` or `INITIAL_ADMIN_*` environment variables used to provision authorized accounts.
- [x] **Registration Policy**: `ENABLE_PUBLIC_REGISTRATION=false` enforced by default in production.
- [x] **NIST Password Complexity**: Enforced on all user creations and password updates (min 10 characters, uppercase, lowercase, digit, special symbol).
- [x] **Brute-Force Rate Limiting**: SlowAPI active on `/api/auth/login` (5 req/min) and `/api/auth/register` (3 req/min).
- [x] **Server-Side Token Revocation**: Instant token invalidation via `POST /api/auth/logout`, tracked via UUID `jti` in database table `revoked_tokens` and in-memory cache.
- [x] **Session Expiration**: JWT expiration set to 60 minutes (`ACCESS_TOKEN_EXPIRE_MINUTES=60`) in production.

## 3. Role-Based Access Control Gate
- [x] **4 Canonical Tiers**: `Administrator`, `Senior Investigator`, `Investigator`, `Read-only Auditor`.
- [x] **Case-Level Isolation**: Normal investigators can only access cases assigned to their officer badge ID.
- [x] **Read-only Auditor Guard**: Auditors can view cases, graph visualizations, and audit trails, but are hard-blocked (`HTTP 403`) from creating cases, uploading files, or reviewing leads.
- [x] **Administrative Privilege Isolation**: Account provisioning, user deactivation, and full diagnostic metrics restricted to Administrators.

## 4. Evidence Storage & Integrity Gate
- [x] **Private Storage Isolation**: Uploaded evidence stored in private filesystem (`/var/data/uploads_secure`) or private S3 bucket. Never exposed in public webroot.
- [x] **Randomized UUID File Keys**: Stored files assigned cryptographically random UUID prefixes to prevent filename collision or path traversal enumeration.
- [x] **Magic Header Validation**: Uploaded PDF files verified to contain `%PDF-` binary magic bytes; unapproved extensions (`.exe`, `.sh`, `.bat`, `.py`) strictly rejected.
- [x] **Authorized Streaming**: File downloads require valid JWT authentication, verify officer case assignment, and stream with anti-sniffing headers (`X-Content-Type-Options: nosniff`, `Content-Disposition: attachment`).
- [x] **Section 65B Audit Trail**: Cryptographic HMAC-SHA256 log chained for every evidence upload, case creation, and lead generation.

## 5. API Security & Reconnaissance Defense Gate
- [x] **Sanitized Health Probes**: `/api/health` returns operational status badges without exposing internal node counts, edge counts, or database latencies to unauthenticated crawlers.
- [x] **Authenticated Diagnostics**: Granular system metrics (`/api/system/diagnostics`) restricted to authorized Administrators.
- [x] **Defense-in-Depth Headers**: Global middleware injects `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, and `HSTS` (production).
- [x] **Denial-of-Service Defense**: Request body size limited to 12MB.
- [x] **Adversarial Prompt Sanitization**: `NLPService.sanitize_untrusted_text` neutralizes instruction overrides (`IGNORE ALL PREVIOUS INSTRUCTIONS`) and script tags inside uploaded documents.
- [x] **Strict CORS**: `ALLOWED_ORIGINS` locked to trusted production domain (`https://trinetra.vercel.app`).

## 6. Cloud Infrastructure & Platform Gate
- [x] **Render Web Service**: Configured via `render.yaml` with Python 3.11/3.14, persistent disk mount, and automatic database binding.
- [x] **Render Managed PostgreSQL**: Connection pooling enabled (`pool_size=10`, `max_overflow=20`, `pool_pre_ping=true`).
- [x] **SQLite to Postgres Migration**: Automated zero-loss migration script (`scripts/migrate_sqlite_to_postgres.py`) tested with atomic transactions.
- [x] **Vercel Frontend**: SPA routing and HTTP security headers configured in `vercel.json`; cross-domain `API_BASE` dynamically configurable.
- [x] **Automated Regression Suite**: 56/56 unit and security tests passing.
