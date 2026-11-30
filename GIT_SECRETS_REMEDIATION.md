# TRINETRA – Git Secrets Remediation & History Cleanup Guide

**Confidentiality Level:** Restricted / Internal Security Advisory  
**Target:** `https://github.com/srujansushma8-glitch/TRINETRA`  
**Date:** November 30, 2026

---

## 1. Incident Assessment: Previously Committed Sensitive Information

In commit `f4b4cb2d1526e780c8f89e8466c0f04148d0c820`, the following files were tracked in git:
1. `.env`: Contained local development `SECRET_KEY` and configuration parameters.
2. `trinetra.db` / `backend/trinetra.db`: SQLite database files containing seeded case records, sample phone numbers, accounts, and test user accounts.
3. `backend/uploads/`: Test evidence files (`BANK_TXN_LAYERED_2026.csv`, `CDR_SYNDICATE_2026.csv`, `SURVEILLANCE_REPORTS_2026.csv`, `TRINETRA_Case_CASE-BLR-2026-088_Report.pdf`).

> [!CAUTION]
> **Credential Rotation Advisory:**
> Any secret key that has ever existed in a Git commit must be treated as permanently compromised.
> 1. In production (Render & Vercel), **DO NOT** use the previous `SECRET_KEY`.
> 2. Generate a fresh, cryptographically secure 64-character secret key:
>    ```bash
>    python -c "import secrets; print(secrets.token_urlsafe(64))"
>    ```
> 3. Store this secret strictly in Render's Environment Variables dashboard (never in code).

---

## 2. Immediate Safe Mitigation (Completed)

1. Staged removal of `.env`, `*.db`, and `backend/uploads/` from Git tracking (`git rm --cached`).
2. Updated `.gitignore` to permanently exclude `.env`, `*.db`, `uploads/`, `*.pdf`, and temporary CSV files.
3. Created an sanitized `.env.example` containing only safe placeholder values.

---

## 3. Optional Git History Purge Procedure (Requires Explicit Approval)

Per security guidelines, **Antigravity will NOT rewrite Git history or execute a force-push without your explicit approval**.

If you wish to completely erase `.env` and `trinetra.db` from the Git commit tree so they cannot be retrieved from history:

### Method A: Using `git-filter-repo` (Recommended by Git)
```bash
# 1. Install git-filter-repo
pip install git-filter-repo

# 2. Run filter to purge sensitive paths across all branches and tags
git filter-repo --invert-paths \
  --path .env \
  --path trinetra.db \
  --path backend/trinetra.db \
  --path-glob "backend/uploads/*"

# 3. Re-add remote
git remote add origin https://github.com/srujansushma8-glitch/TRINETRA.git

# 4. Force push rewritten history (DESTRUCTIVE: Requires approval)
git push origin --force --all
```

### Impact Warning
- Force-pushing rewritten history changes commit hashes (`SHA-1`).
- Anyone with an existing clone of the repo will need to re-clone or execute `git reset --hard origin/main`.
