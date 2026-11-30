# TRINETRA – Production Deployment Architecture & Manual Guide

This document provides step-by-step instructions for deploying the **TRINETRA Forensic Intelligence Platform** across **Render** (FastAPI Backend + Managed PostgreSQL) and **Vercel** (Static Forensic SPA Frontend).

---

## Architecture Topology

```
+-------------------------------------------------------------+
|                INVESTIGATOR WORKSTATIONS                    |
|             (Modern Chromium / Firefox Browser)             |
+------------------------------+------------------------------+
                               | HTTPS
                               v
+-------------------------------------------------------------+
|               FRONTEND TIER (Vercel Global Edge)            |
| - Domain: https://trinetra.vercel.app                       |
| - Static Assets: HTML5, CSS3, ES6 SPA                       |
| - Strict CSP, Anti-Clickjacking, No-Sniff Headers           |
+------------------------------+------------------------------+
                               | REST API (JWT Bearer / JSON)
                               v
+-------------------------------------------------------------+
|                BACKEND TIER (Render Cloud)                  |
| - Service: https://trinetra-api.onrender.com                |
| - ASGI Engine: Uvicorn + FastAPI (Python 3.11+)             |
| - Enforces 4-Tier RBAC, JWT Auth, Invalidation Blacklist    |
| - Audit Trail Chaining with SHA-256 Merkle-Style Logs       |
+---------------+-----------------------------+---------------+
                |                             |
                v                             v
+-------------------------------+   +-------------------------------+
|     DATABASE TIER (Render)    |   |     EVIDENCE STORAGE TIER     |
| - Engine: PostgreSQL 16+      |   | - Render Persistent Disk /    |
| - Connection Pooling (p-ping) |   |   Private AWS S3 / R2 Bucket  |
| - SSL Required (verify-full)  |   | - Randomized UUID Keys        |
| - Row-level Case Isolation    |   | - SHA-256 Checksums           |
+-------------------------------+   +-------------------------------+
```

---

## 1. Backend Deployment on Render

### Step 1: Create PostgreSQL Database on Render
1. Navigate to the **Render Dashboard** (`dashboard.render.com`).
2. Click **New +** -> **PostgreSQL**.
3. Configure the database:
   - **Name:** `trinetra-postgres`
   - **Database:** `trinetra`
   - **User:** `trinetra_officer`
   - **Region:** `Singapore` (or nearest region)
   - **Plan:** `Standard` (or `Starter`)
4. Copy the **Internal Database URL** (for Render web services) and **External Database URL** (for initial migration).

### Step 2: Deploy Web Service
1. In Render Dashboard, click **New +** -> **Web Service**.
2. Connect your repository: `https://github.com/srujansushma8-glitch/TRINETRA`.
3. Configure settings:
   - **Name:** `trinetra-api`
   - **Runtime:** `Python 3`
   - **Build Command:**
     ```bash
     pip install --upgrade pip && pip install -r backend/requirements.txt
     ```
   - **Start Command:**
     ```bash
     cd backend && uvicorn app.main:app --host 0.0.0.0 --port $PORT
     ```
   - **Health Check Path:** `/api/health`

### Step 3: Configure Render Environment Variables
Add the following in the **Environment** tab:

| Variable | Recommended Value | Purpose |
|---|---|---|
| `ENVIRONMENT` | `production` | Enables HSTS, strict cookies, secure logs |
| `SECRET_KEY` | *(Click "Generate" or use 64-char random)* | Cryptographic JWT signing key |
| `ALGORITHM` | `HS256` | JWT HMAC hashing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | 1-hour session token lifetime |
| `ENABLE_PUBLIC_REGISTRATION` | `false` | Disables unauthenticated registration |
| `DATABASE_URL` | *(Reference `trinetra-postgres`)* | Managed PostgreSQL connection |
| `DB_POOL_SIZE` | `10` | SQLAlchemy connection pool |
| `DB_MAX_OVERFLOW` | `20` | Max overflow connections |
| `DB_POOL_PRE_PING` | `true` | Prevents stale connection drops |
| `ALLOWED_ORIGINS` | `https://trinetra.vercel.app` | Restricts CORS strictly to frontend |
| `STORAGE_BACKEND` | `local` (or `s3`) | Evidence vault mode |
| `UPLOAD_DIR` | `/var/data/uploads_secure` | Persistent disk mount path |

### Step 4: Attach Persistent Disk (For Local Storage Mode)
1. In `trinetra-api` settings, go to **Disks**.
2. Click **Add Disk**:
   - **Name:** `trinetra-evidence-vault`
   - **Mount Path:** `/var/data/uploads_secure`
   - **Size:** `10 GB` (or larger depending on case load)

---

## 2. Frontend Deployment on Vercel

### Step 1: Import Project into Vercel
1. Log in to [Vercel](https://vercel.com).
2. Click **Add New...** -> **Project**.
3. Select `srujansushma8-glitch/TRINETRA`.
4. Configure Project:
   - **Framework Preset:** `Other`
   - **Root Directory:** `./` (or `frontend`)
   - Vercel automatically detects `vercel.json` and configures routing & security headers.

### Step 2: Configure API Endpoint
In `frontend/index.html` or through `window.__TRINETRA_API_URL__`:
```html
<script>
  window.__TRINETRA_API_URL__ = "https://trinetra-api.onrender.com";
</script>
```
Or open the investigator console and execute:
```javascript
localStorage.setItem('TRINETRA_API_URL', 'https://trinetra-api.onrender.com');
```

---

## 3. Post-Deployment Verification

1. **Verify Backend Health:**
   ```bash
   curl -i https://trinetra-api.onrender.com/api/health
   # Must return HTTP 200 with {"status": "HEALTHY"}
   ```

2. **Verify Security Headers:**
   ```bash
   curl -I https://trinetra.vercel.app/
   # Confirm presence of:
   # X-Content-Type-Options: nosniff
   # X-Frame-Options: DENY
   # Referrer-Policy: strict-origin-when-cross-origin
   ```

3. **Verify Public Registration Lockdown:**
   ```bash
   curl -X POST https://trinetra-api.onrender.com/api/auth/register \
     -H "Content-Type: application/json" \
     -d '{"username":"hacker","email":"h@test.com","password":"Password123!"}'
   # Must return HTTP 403 Forbidden with "Public investigator registration is disabled"
   ```
