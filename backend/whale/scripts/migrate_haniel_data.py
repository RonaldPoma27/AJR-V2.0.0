"""One-shot, repeatability-guarded Haniel -> Whale PostgreSQL data copier.

Run with the target DATABASE_URL already selected in the environment:
    python -m whale.scripts.migrate_haniel_data
The legacy source URL is requested through getpass and is never echoed or logged.
The command refuses non-empty target tables and performs the target copy atomically.
"""
from __future__ import annotations
import getpass
import hashlib
import json
import os
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import django
from django.db import connection, transaction
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url
from psycopg.types.json import Jsonb

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "whale_config.settings")
django.setup()

TABLES = [
    "users", "client_orders", "job_applications", "partners", "services",
    "portfolio_items", "portfolio_media", "blog_posts", "tickets", "ticket_updates",
    "ticket_comments", "support_tickets", "support_messages", "audit_logs", "ip_blocks",
    "backup_emails", "backup_email_challenges", "backup_email_rate_events", "email_outbox",
    "prompt_templates", "agile_projects", "agile_memberships", "agile_sprints",
    "agile_work_items", "agile_sprint_items", "agile_work_item_history", "agile_work_item_comments",
]


def source_engine(url: str):
    parsed = make_url(url)
    if parsed.drivername in {"postgres", "postgresql", "postgresql+asyncpg"}:
        parsed = parsed.set(drivername="postgresql+psycopg")
    if parsed.drivername != "postgresql+psycopg":
        raise ValueError("La base de origen debe ser PostgreSQL")
    return create_engine(parsed, pool_pre_ping=True, future=True)


def canonical(value):
    if isinstance(value, (datetime, date)): return value.isoformat()
    if isinstance(value, Decimal): return str(value)
    if isinstance(value, dict): return {str(k): canonical(v) for k, v in sorted(value.items())}
    if isinstance(value, (list, tuple)): return [canonical(v) for v in value]
    if isinstance(value, bytes): return value.hex()
    return value


def digest_rows(rows):
    digest = hashlib.sha256()
    for row in rows:
        digest.update(json.dumps(canonical(tuple(row)), ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode())
        digest.update(b"\n")
    return digest.hexdigest()


def quote(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def main():
    source_url = getpass.getpass("URL PostgreSQL de origen Haniel (no se mostrará): ").strip()
    if not source_url:
        raise SystemExit("Se requiere la URL de origen.")
    source = source_engine(source_url)
    inspector = inspect(source)
    missing = [name for name in TABLES if not inspector.has_table(name)]
    if missing:
        raise SystemExit("Faltan tablas en origen: " + ", ".join(missing))

    report = {"source": "Haniel PostgreSQL", "target": "DATABASE_URL configurada", "tables": {}, "status": "running"}
    with source.connect().execution_options(isolation_level="REPEATABLE READ") as src:
        with src.begin():
            src.execute(text("SET TRANSACTION READ ONLY"))
            with transaction.atomic():
                with connection.cursor() as dst:
                    for table in TABLES:
                        cols = [c["name"] for c in inspector.get_columns(table)]
                        pk = inspector.get_pk_constraint(table).get("constrained_columns") or []
                        if not pk:
                            raise RuntimeError(f"La tabla {table} no declara clave primaria; se cancela para no perder identidad.")
                        dst.execute(f"SELECT COUNT(*) FROM {quote(table)}")
                        if dst.fetchone()[0] != 0:
                            raise RuntimeError(f"La tabla destino {table} no está vacía; no se sobrescribe ni mezcla información.")
                        order = ", ".join(quote(c) for c in pk)
                        source_rows = src.execution_options(stream_results=True).execute(text(f"SELECT * FROM {quote(table)} ORDER BY {order}"))
                        placeholders = ", ".join(["%s"] * len(cols))
                        insert_sql = f"INSERT INTO {quote(table)} ({', '.join(quote(c) for c in cols)}) VALUES ({placeholders})"
                        src_digest = hashlib.sha256()
                        copied = 0
                        deferred_epics = []
                        epic_index = cols.index("project_epic_id") if table == "agile_work_items" and "project_epic_id" in cols else None
                        while True:
                            batch = source_rows.fetchmany(500)
                            if not batch: break
                            values = []
                            for row in batch:
                                tuple_values = tuple(row)
                                src_digest.update(json.dumps(canonical(tuple_values), ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode())
                                src_digest.update(b"\n")
                                if epic_index is not None and tuple_values[epic_index] is not None:
                                    deferred_epics.append((tuple_values[epic_index], tuple_values[cols.index("id")]))
                                    mutable = list(tuple_values); mutable[epic_index] = None; tuple_values = tuple(mutable)
                                values.append(tuple(Jsonb(v) if isinstance(v, (dict, list)) else v for v in tuple_values))
                            dst.executemany(insert_sql, values)
                            copied += len(values)
                        if deferred_epics:
                            dst.executemany(f"UPDATE {quote(table)} SET {quote('project_epic_id')} = %s WHERE {quote('id')} = %s", deferred_epics)
                        dst.execute(f"SELECT COUNT(*) FROM {quote(table)}")
                        target_count = dst.fetchone()[0]
                        target_cursor = connection.chunked_cursor()
                        target_cursor.execute(f"SELECT * FROM {quote(table)} ORDER BY {order}")
                        target_hash = hashlib.sha256()
                        while True:
                            target_batch = target_cursor.fetchmany(500)
                            if not target_batch: break
                            for target_row in target_batch:
                                target_hash.update(json.dumps(canonical(tuple(target_row)), ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode())
                                target_hash.update(b"\n")
                        target_digest = target_hash.hexdigest()
                        target_cursor.close()
                        source_hash = src_digest.hexdigest()
                        if target_count != copied or source_hash != target_digest:
                            raise RuntimeError(f"Reconciliación fallida en {table}: count/hash no coinciden; rollback completo.")
                        report["tables"][table] = {"rows": copied, "sha256": source_hash, "verified": True}
                        # Restore SERIAL sequences after preserving explicit primary keys.
                        if pk == ["id"]:
                            dst.execute("SELECT pg_get_serial_sequence(%s, 'id')", [table])
                            sequence = dst.fetchone()[0]
                            if sequence:
                                dst.execute(f"SELECT setval(%s, COALESCE((SELECT MAX(id) FROM {quote(table)}), 1), EXISTS(SELECT 1 FROM {quote(table)}))", [sequence])
    report["status"] = "verified"
    output = Path("whale-migration-report.json")
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    source.dispose()
    print(f"Migración verificada. Informe: {output.resolve()}")
    print(f"Tablas: {len(report['tables'])}; filas: {sum(x['rows'] for x in report['tables'].values())}")


if __name__ == "__main__":
    main()
