# TRINETRA – Database Migration & Disaster Recovery Guide

This guide details the procedure for migrating TRINETRA data from local development SQLite into production managed PostgreSQL on Render, including rollback and backup procedures.

---

## 1. Migration Overview

- **Source Database:** SQLite 3 (`trinetra.db` / `backend/trinetra.db`)
- **Target Database:** PostgreSQL 16+ on Render
- **Strategy:** Schema creation via SQLAlchemy Core + Dependency-ordered record replication + Row-level validation
- **Data Safety:** The local SQLite database is read-only during migration and is **never deleted**.

---

## 2. Pre-Migration Prerequisites

1. Ensure the PostgreSQL database service is running on Render and accessible via external connection string.
2. Ensure Python 3.10+ with `psycopg2-binary` or `asyncpg` is installed:
   ```bash
   pip install psycopg2-binary
   ```
3. Create a safety backup of your local SQLite database:
   ```bash
   # Windows PowerShell
   Copy-Item "backend/trinetra.db" "backend/trinetra.db.pre_migration_backup"
   ```

---

## 3. Executing Migration to PostgreSQL

Run the automated migration tool:

```bash
cd backend
python scripts/migrate_sqlite_to_postgres.py --postgres-url "postgresql://trinetra_officer:YOUR_PASSWORD@dpg-xxxxx.singapore-postgres.render.com/trinetra?sslmode=require"
```

### Expected Output
```
======================================================================
TRINETRA SQLITE TO POSTGRESQL PRODUCTION MIGRATION
======================================================================
[+] Source SQLite Database: C:\...\backend\trinetra.db
[+] Target PostgreSQL Database: postgresql://trinetra_officer:****@dpg-xxxxx...
[+] Successfully connected to PostgreSQL instance.
[+] Creating relational schema and foreign keys in PostgreSQL...
[>] Migrating 'users' (3 records)... DONE
[>] Migrating 'cases' (5 records)... DONE
[>] Migrating 'casemaster' (5 records)... DONE
[>] Migrating 'evidence_files' (4 records)... DONE
[>] Migrating 'cdr_records' (150 records)... DONE
[>] Migrating 'bank_transactions' (42 records)... DONE
[>] Migrating 'investigative_leads' (8 records)... DONE
[>] Migrating 'audit_logs' (558 records)... DONE
[>] Migrating 'graph_nodes' (106 records)... DONE
[>] Migrating 'graph_edges' (466 records)... DONE
======================================================================
[SUCCESS] Migration completed! Total records migrated: 1347
======================================================================
```

---

## 4. Rollback Procedure

If the migration encounters network interruption or schema errors:

1. **Immediate State Rollback:**
   The migration tool wraps all table insertions in a single atomic PostgreSQL transaction. If any failure occurs, a full `ROLLBACK` is issued automatically.
2. **Reverting Application to SQLite:**
   In Render or local environment, simply switch the `DATABASE_URL` environment variable back to SQLite:
   ```env
   DATABASE_URL=sqlite:///./trinetra.db
   ```
3. The original SQLite database remains untouched and fully functional.

---

## 5. Ongoing Production PostgreSQL Backups on Render

1. **Automated Daily Backups:**
   Render Managed PostgreSQL includes automated daily physical backups retained for 7 days.
2. **On-Demand Manual Snapshot:**
   ```bash
   pg_dump "postgresql://trinetra_officer:PASS@dpg-xxxxx/trinetra?sslmode=require" > trinetra_backup_$(date +%Y%m%d).sql
   ```
3. **Restoring from SQL Dump:**
   ```bash
   psql "postgresql://trinetra_officer:PASS@dpg-xxxxx/trinetra?sslmode=require" < trinetra_backup_20261130.sql
   ```
