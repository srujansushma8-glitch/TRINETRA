# TRINETRA – Production Readiness & Security Checklist

Before cutting over TRINETRA to live forensic operations, verify each gate below:

---

## 1. Secrets & Credentials Gate
- [ ] No `.env` files tracked in git (`git status` shows `.env` untracked or ignored).
- [ ] Fresh cryptographically random 64-char `SECRET_KEY` set exclusively in Render dashboard.
- [ ] All default demo passwords rotated across Administrator and Investigator accounts.
- [ ] GitHub repository confirmed private.
- [ ] `.env.example` verified containing only placeholder values.

## 2. Authentication & Access Control Gate
- [ ] `ENABLE_PUBLIC_REGISTRATION=false` confirmed in production environment.
- [ ] Password complexity validator active (min 10 characters, upper, lower, digit, symbol).
- [ ] 5 consecutive failed attempts locks account for 15 minutes.
- [ ] Server-side token invalidation verified upon `/api/auth/logout`.
- [ ] Session duration set to maximum 60 minutes (`ACCESS_TOKEN_EXPIRE_MINUTES=60`).
- [ ] Deactivating an account immediately blocks subsequent requests.

## 3. Role-Based Access Control Gate
- [ ] 4-Tier Roles active: `Administrator`, `Senior Investigator`, `Investigator`, `Read-only Auditor`.
- [ ] Investigators can only view, search, and download evidence for cases assigned to them.
- [ ] `Read-only Auditor` accounts can review dockets and audit logs but are blocked from creating cases, uploading files, or reviewing leads.
- [ ] Case reassignment restricted strictly to `Senior Investigator` and `Administrator`.

## 4. Evidence Integrity & Storage Gate
- [ ] Private object storage or secure persistent disk mounted at `/var/data/uploads_secure`.
- [ ] Storage keys use randomized UUID identifiers (no predictable filenames).
- [ ] Executable file uploads (`.exe`, `.sh`, `.bat`, `.py`, `.js`, `.html`) strictly rejected.
- [ ] PDF uploads validate `%PDF-` magic byte structure.
- [ ] All file downloads require authentication and verify user case authorization.
- [ ] Evidence downloads emit `X-Content-Type-Options: nosniff` and `Content-Disposition: attachment`.
- [ ] Every upload and download logged in cryptographic audit trail with SHA-256 integrity hash.

## 5. API & Network Security Gate
- [ ] CORS `ALLOWED_ORIGINS` strictly limited to production Vercel domain (`https://trinetra.vercel.app`).
- [ ] Security headers active: `X-Content-Type-Options`, `X-Frame-Options: DENY`, `X-XSS-Protection`, `Referrer-Policy`, `HSTS`.
- [ ] Request body size limit (12MB) enforced to prevent denial-of-service memory exhaustion.
- [ ] High-level `/api/health` returns sanitized response without internal database latencies or node telemetry.

## 6. Database Gate
- [ ] Managed PostgreSQL 16+ deployed on Render with SSL mode enabled.
- [ ] Connection pool parameters configured (`pool_size=10`, `max_overflow=20`, `pool_pre_ping=true`).
- [ ] Automated daily snapshots enabled on Render PostgreSQL.
- [ ] SQLite source database safely backed up.
