#!/usr/bin/env python3
"""
Standalone script to delete old, unreferenced upload files.
Run from host: python cleanup_upload_files.py --days 30 --dry-run
Or via docker: docker compose exec -T api python /app/api/../scripts/cleanup_upload_files/cleanup_upload_files.py ...
"""
import argparse
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Add api to path when run from scripts folder
_SCRIPT_DIR = Path(__file__).resolve().parent
_API_DIR = _SCRIPT_DIR.parent.parent / "api"
if _API_DIR.exists():
    sys.path.insert(0, str(_API_DIR.parent))

# Load .env from docker folder (when running from host; in container env is already set)
_DOCKER_ENV = _SCRIPT_DIR.parent.parent / "docker" / ".env"
if _DOCKER_ENV.exists() and not os.environ.get("DB_HOST"):
    with open(_DOCKER_ENV) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if k and k not in os.environ:
                    os.environ[k] = v


def main():
    parser = argparse.ArgumentParser(description="Delete old unreferenced upload files")
    parser.add_argument("--days", type=int, default=30, help="Delete files older than N days")
    parser.add_argument("--dry-run", action="store_true", help="Only list, do not delete")
    parser.add_argument("--force", action="store_true", help="Skip confirmation")
    parser.add_argument("--batch-size", type=int, default=100, help="Max files per run")
    parser.add_argument("--storage-root", type=str, default=None, help="Storage root path (default: docker/volumes/app/storage)")
    args = parser.parse_args()

    import psycopg2
    from psycopg2.extras import RealDictCursor

    # DB config
    db_config = {
        "host": os.environ.get("DB_HOST", "localhost"),
        "port": int(os.environ.get("DB_PORT", 5432)),
        "database": os.environ.get("DB_DATABASE", "dify"),
        "user": os.environ.get("DB_USERNAME", "postgres"),
        "password": os.environ.get("DB_PASSWORD", "difyai123456"),
    }

    # Storage root - upload_files/{tenant_id}/{uuid}.ext
    if args.storage_root:
        storage_root = Path(args.storage_root)
    elif Path("/app/api/storage").exists():
        # Running inside Dify api container
        storage_root = Path("/app/api/storage")
    else:
        # Running from host - use docker volumes
        storage_root = _SCRIPT_DIR.parent.parent / "docker" / "volumes" / "app" / "storage"
    if not storage_root.exists():
        print(f"Error: Storage path not found: {storage_root}")
        print("  Use --storage-root or set OPENDAL_FS_ROOT. In Docker api container, use /app/api/storage")
        sys.exit(1)

    cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=args.days)
    print(f"Finding upload files older than {args.days} days (before {cutoff.isoformat()}Z)...")

    conn = psycopg2.connect(**db_config)

    try:
        # Collect referenced upload_file ids
        referenced = set()
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT data_source_info::json->>'upload_file_id' AS id FROM documents
                WHERE data_source_type = 'upload_file' AND data_source_info IS NOT NULL
                """
            )
            for row in cur.fetchall():
                if row[0]:
                    referenced.add(row[0])

            cur.execute("SELECT upload_file_id FROM message_files WHERE upload_file_id IS NOT NULL")
            for row in cur.fetchall():
                referenced.add(row[0])

            cur.execute("SELECT upload_file_id FROM workflow_draft_variable_files")
            for row in cur.fetchall():
                referenced.add(row[0])

            cur.execute("SELECT file_id FROM workflow_node_execution_offload")
            for row in cur.fetchall():
                referenced.add(row[0])

            cur.execute(
                """
                SELECT sab.attachment_id FROM segment_attachment_bindings sab
                INNER JOIN upload_files uf ON uf.id = sab.attachment_id
                """
            )
            for row in cur.fetchall():
                referenced.add(row[0])

        print(f"Found {len(referenced)} referenced upload file IDs.")

        # Find old unreferenced files
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            if referenced:
                cur.execute(
                    """
                    SELECT id, key, name, created_at FROM upload_files
                    WHERE created_at < %s AND id::text NOT IN (SELECT unnest(%s::text[]))
                    LIMIT %s
                    """,
                    (cutoff, list(referenced), args.batch_size),
                )
            else:
                cur.execute(
                    """
                    SELECT id, key, name, created_at FROM upload_files
                    WHERE created_at < %s
                    LIMIT %s
                    """,
                    (cutoff, args.batch_size),
                )
            to_delete = cur.fetchall()

        if not to_delete:
            print("No old unreferenced upload files to delete.")
            return

        print(f"Found {len(to_delete)} upload files to delete:")
        for f in to_delete[:10]:
            print(f"  - {f['id']} ({f['key']}, created {f['created_at']})")
        if len(to_delete) > 10:
            print(f"  ... and {len(to_delete) - 10} more")

        if args.dry_run:
            print(f"Dry run: would delete {len(to_delete)} files. Run without --dry-run to delete.")
            return

        if not args.force:
            reply = input(f"Do you want to delete {len(to_delete)} upload files? [y/N]: ")
            if reply.lower() not in ("y", "yes"):
                print("Aborted.")
                return

        # Delete from storage and DB
        deleted = 0
        errors = 0
        for f in to_delete:
            file_path = storage_root / f["key"]
            try:
                if file_path.exists():
                    file_path.unlink()
                with conn.cursor() as cur:
                    cur.execute("DELETE FROM upload_files WHERE id = %s", (f["id"],))
                conn.commit()
                deleted += 1
                print(f"  Deleted: {f['key']}")
            except Exception as e:
                conn.rollback()
                errors += 1
                print(f"  Error deleting {f['id']}: {e}")

        if errors == 0:
            print(f"Successfully deleted {deleted} upload files.")
        else:
            print(f"Deleted {deleted} files, {errors} errors.")

    finally:
        conn.close()


if __name__ == "__main__":
    main()
