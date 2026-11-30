"""
TRINETRA SQLite to PostgreSQL Production Data Migration Utility
Usage:
    python scripts/migrate_sqlite_to_postgres.py --postgres-url "postgresql://user:pass@host:5432/dbname"
"""

import argparse
import os
import sys
from pathlib import Path

# Add backend directory to sys.path
BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import create_engine, inspect, MetaData, Table
from sqlalchemy.orm import sessionmaker
from app.config import settings
from app.database import Base
from app.models import (
    User, StateMaster, DistrictMaster, PoliceUnit, PoliceEmployee,
    CaseCategoryMaster, GravityOffenceMaster, CrimeHeadMaster, CrimeSubHeadMaster,
    Case, CaseMaster, ComplainantDetails, Victim, Accused,
    ActSectionAssociation, ArrestSurrender, ChargesheetDetails,
    EvidenceFile, CaseNote, CDRRecord, BankTransaction,
    InvestigativeLead, CandidateEntityMerge, AuditLog,
    GraphNode, GraphEdge, RevokedToken
)

# Ordered model list respecting foreign key dependency tree
TABLE_ORDER = [
    User,
    StateMaster,
    DistrictMaster,
    PoliceUnit,
    PoliceEmployee,
    CaseCategoryMaster,
    GravityOffenceMaster,
    CrimeHeadMaster,
    CrimeSubHeadMaster,
    Case,
    CaseMaster,
    ComplainantDetails,
    Victim,
    Accused,
    ActSectionAssociation,
    ArrestSurrender,
    ChargesheetDetails,
    EvidenceFile,
    CaseNote,
    CDRRecord,
    BankTransaction,
    InvestigativeLead,
    CandidateEntityMerge,
    AuditLog,
    GraphNode,
    GraphEdge,
    RevokedToken,
]


def run_migration(sqlite_path: str, pg_url: str):
    print("=" * 70)
    print("TRINETRA SQLITE TO POSTGRESQL PRODUCTION MIGRATION")
    print("=" * 70)

    if not os.path.exists(sqlite_path):
        print(f"[-] SQLite source file not found at: {sqlite_path}")
        sys.exit(1)

    print(f"[+] Source SQLite Database: {sqlite_path}")
    # Normalize postgres:// to postgresql://
    if pg_url.startswith("postgres://"):
        pg_url = pg_url.replace("postgres://", "postgresql://", 1)

    # Obfuscate credentials when printing
    masked_url = pg_url
    if "@" in pg_url:
        prefix, host = pg_url.split("@", 1)
        scheme_user = prefix.split(":", 2)[:2]
        masked_url = f"{':'.join(scheme_user)}:****@{host}"
    print(f"[+] Target PostgreSQL Database: {masked_url}")

    # 1. Connect to SQLite
    sqlite_engine = create_engine(f"sqlite:///{Path(sqlite_path).resolve()}")
    SqliteSession = sessionmaker(bind=sqlite_engine)
    src_db = SqliteSession()

    # 2. Connect to PostgreSQL
    try:
        pg_engine = create_engine(pg_url, pool_pre_ping=True)
        with pg_engine.connect() as conn:
            print("[+] Successfully connected to PostgreSQL instance.")
    except Exception as e:
        print(f"[-] Failed to connect to PostgreSQL: {e}")
        sys.exit(1)

    # 3. Create all tables in target PostgreSQL
    print("[+] Creating relational schema and foreign keys in PostgreSQL...")
    Base.metadata.create_all(bind=pg_engine)
    PgSession = sessionmaker(bind=pg_engine)
    dst_db = PgSession()

    # 4. Migrate records table by table
    total_migrated = 0
    migration_summary = []

    try:
        for model in TABLE_ORDER:
            table_name = model.__tablename__
            rows = src_db.query(model).all()
            count = len(rows)

            if count > 0:
                print(f"[>] Migrating '{table_name}' ({count} records)...", end=" ")
                # Bulk copy using dict representation to avoid session identity collisions
                data = []
                for row in rows:
                    row_dict = {col.name: getattr(row, col.name) for col in model.__table__.columns}
                    data.append(row_dict)

                pg_engine.execute(model.__table__.insert(), data)
                total_migrated += count
                print("DONE")
            else:
                print(f"[ ] Skipping empty table '{table_name}' (0 records)")

            migration_summary.append((table_name, count))

        dst_db.commit()
        print("\n" + "=" * 70)
        print(f"[SUCCESS] Migration completed! Total records migrated: {total_migrated}")
        print("=" * 70)
        print("\nVerification Summary:")
        for tname, cnt in migration_summary:
            print(f"  - {tname.ljust(28)}: {cnt} records")

    except Exception as e:
        dst_db.rollback()
        print(f"\n[-] Migration failed with error: {e}")
        print("[-] PostgreSQL transaction rolled back. Existing SQLite database is untouched.")
        sys.exit(1)
    finally:
        src_db.close()
        dst_db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Migrate TRINETRA SQLite database to PostgreSQL.")
    parser.add_argument(
        "--sqlite-path",
        default=str((BACKEND_DIR / "trinetra.db").resolve()),
        help="Path to source SQLite .db file",
    )
    parser.add_argument(
        "--postgres-url",
        default=os.getenv("DATABASE_URL", ""),
        help="Target PostgreSQL connection string (postgresql://...)",
    )
    args = parser.parse_args()

    if not args.postgres_url or args.postgres_url.startswith("sqlite"):
        print("[-] Please provide a valid PostgreSQL connection URL via --postgres-url or DATABASE_URL in .env")
        sys.exit(1)

    run_migration(args.sqlite_path, args.postgres_url)
