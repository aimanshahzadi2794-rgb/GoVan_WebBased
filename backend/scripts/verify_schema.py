"""Read-only exact schema check for local SQLite Alembic adoption.

Run from backend/: python scripts/verify_schema.py ..\\path\\to\\database.db
The target is opened with SQLite mode=ro and is never stamped or migrated.
"""
import argparse
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.models import Base  # noqa: E402

BASELINE_REVISION = "f9ede49136c8"
DATASET_REVISION = "b85a1479640d"
HEAD_REVISION = "d7c2a91b4e60"
STAGE_REVISIONS = {
    "baseline": BASELINE_REVISION,
    "dataset": DATASET_REVISION,
    "head": HEAD_REVISION,
}


def _quote(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _schema_error(conn: sqlite3.Connection) -> list[str]:
    errors: list[str] = []
    actual_tables = {
        row[0] for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )
    }
    version_exists = "alembic_version" in actual_tables
    if version_exists:
        versions = [r[0] for r in conn.execute("SELECT version_num FROM alembic_version")]
        if versions:
            errors.append(f"database is already versioned at {versions}; verifier expects unstamped schema")
        actual_tables.remove("alembic_version")
    expected_tables = set(Base.metadata.tables)
    if actual_tables != expected_tables:
        errors.append(
            f"table set differs; missing={sorted(expected_tables-actual_tables)}, "
            f"extra={sorted(actual_tables-expected_tables)}"
        )

    for table_name in sorted(expected_tables & actual_tables):
        table = Base.metadata.tables[table_name]
        actual_cols = {
            r[1]: r for r in conn.execute(f"PRAGMA table_info({_quote(table_name)})")
        }
        expected_cols = {column.name: column for column in table.columns}
        if set(actual_cols) != set(expected_cols):
            errors.append(
                f"{table_name}: columns differ; missing={sorted(set(expected_cols)-set(actual_cols))}, "
                f"extra={sorted(set(actual_cols)-set(expected_cols))}"
            )
            continue
        for name, column in expected_cols.items():
            _cid, _name, declared_type, notnull, default, pk = actual_cols[name]
            expected_type = column.type.compile(dialect=conn.dialect) if hasattr(conn, "dialect") else str(column.type)
            # SQLite's declared type spelling is compared case-insensitively.
            if declared_type.upper() != expected_type.upper():
                errors.append(f"{table_name}.{name}: type {declared_type!r}, expected {expected_type!r}")
            expected_notnull = not column.nullable or column.primary_key
            if bool(notnull) != bool(expected_notnull):
                errors.append(f"{table_name}.{name}: nullability differs")
            if bool(pk) != bool(column.primary_key):
                errors.append(f"{table_name}.{name}: primary-key membership differs")
            expected_default = None if column.server_default is None else str(column.server_default.arg)
            if (default is None) != (expected_default is None):
                errors.append(f"{table_name}.{name}: server default differs ({default!r} vs {expected_default!r})")

        expected_pk = [c.name for c in table.primary_key.columns]
        actual_pk = [r[1] for r in sorted(actual_cols.values(), key=lambda row: row[5]) if r[5]]
        if actual_pk != expected_pk:
            errors.append(f"{table_name}: primary key differs ({actual_pk} vs {expected_pk})")

        expected_fks = sorted(
            (fk.parent.name, fk.column.table.name, fk.column.name, (fk.ondelete or "NO ACTION").upper())
            for fk in table.foreign_keys
        )
        actual_fks = sorted(
            (r[3], r[2], r[4], (r[6] or "NO ACTION").upper())
            for r in conn.execute(f"PRAGMA foreign_key_list({_quote(table_name)})")
        )
        if actual_fks != expected_fks:
            errors.append(f"{table_name}: foreign keys differ ({actual_fks} vs {expected_fks})")

        expected_unique = sorted(
            tuple(c.name for c in constraint.columns)
            for constraint in table.constraints if constraint.__class__.__name__ == "UniqueConstraint"
        ) + sorted(tuple(index.columns.keys()) for index in table.indexes if index.unique)
        actual_unique = []
        actual_named_indexes = set()
        for ix in conn.execute(f"PRAGMA index_list({_quote(table_name)})"):
            ix_name, unique, origin = ix[1], bool(ix[2]), ix[3]
            ix_columns = tuple(
                row[2] for row in conn.execute(f"PRAGMA index_info({_quote(ix_name)})")
            )
            if unique and origin in {"u", "c"}:
                actual_unique.append(ix_columns)
            if origin == "c":
                actual_named_indexes.add((ix_name, ix_columns, unique))
        if sorted(actual_unique) != sorted(expected_unique):
            errors.append(f"{table_name}: unique constraints differ ({sorted(actual_unique)} vs {sorted(expected_unique)})")

        expected_indexes = {
            (index.name, tuple(index.columns.keys()), bool(index.unique))
            for index in table.indexes
        }
        if actual_named_indexes != expected_indexes:
            errors.append(
                f"{table_name}: named indexes differ; missing={sorted(expected_indexes-actual_named_indexes)}, "
                f"extra={sorted(actual_named_indexes-expected_indexes)}"
            )

    fk_errors = list(conn.execute("PRAGMA foreign_key_check"))
    if fk_errors:
        errors.append(f"foreign_key_check found {len(fk_errors)} violation(s): {fk_errors[:10]}")
    return errors


def verify(path: Path) -> list[str]:
    resolved = path.resolve(strict=True)
    uri = "file:" + resolved.as_posix() + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    try:
        return _schema_error(conn)
    finally:
        conn.close()


def verify_against(path: Path, expected_path: Path, stage: str) -> list[str]:
    """Compare SQLite schema structures read-only; ignores only Alembic's version table."""
    target = sqlite3.connect("file:" + path.resolve(strict=True).as_posix() + "?mode=ro", uri=True)
    expected = sqlite3.connect("file:" + expected_path.resolve(strict=True).as_posix() + "?mode=ro", uri=True)

    def signature(conn):
        tables = sorted(r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' AND name!='alembic_version'"
        ))
        result = {}
        for table in tables:
            q = _quote(table)
            columns = tuple(tuple(r) for r in conn.execute(f"PRAGMA table_info({q})"))
            foreign_keys = tuple(sorted(
                (r[2], r[3], r[4], r[5], r[6], r[7])
                for r in conn.execute(f"PRAGMA foreign_key_list({q})")
            ))
            indexes = []
            for ix in conn.execute(f"PRAGMA index_list({q})"):
                name, unique, origin, partial = ix[1], bool(ix[2]), ix[3], bool(ix[4])
                cols = tuple(tuple(r[2:]) for r in conn.execute(f"PRAGMA index_xinfo({_quote(name)})") if r[5])
                indexes.append((name, unique, origin, partial, cols))
            result[table] = (columns, foreign_keys, tuple(sorted(indexes)))
        return result

    try:
        expected_has_version = expected.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='alembic_version'"
        ).fetchone()
        expected_versions = [r[0] for r in expected.execute("SELECT version_num FROM alembic_version")] if expected_has_version else []
        if not expected_versions:
            return ["expected database must be a versioned Alembic schema-stage database"]
        if len(expected_versions) != 1 or expected_versions[0] not in set(STAGE_REVISIONS.values()):
            return [f"expected database must have one known migration revision; found {expected_versions}"]
        version_exists = target.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='alembic_version'"
        ).fetchone()
        if version_exists:
            versions = [r[0] for r in target.execute("SELECT version_num FROM alembic_version")]
            if versions and versions != [STAGE_REVISIONS[stage]]:
                return [f"target revision {versions} does not match requested {stage} stage ({STAGE_REVISIONS[stage]})"]
        elif stage != "baseline":
            return [f"target has no Alembic revision state; expected {stage} stage ({STAGE_REVISIONS[stage]})"]
        actual, wanted = signature(target), signature(expected)
        errors = []
        if actual.keys() != wanted.keys():
            errors.append(f"table set differs; missing={sorted(wanted.keys()-actual.keys())}, extra={sorted(actual.keys()-wanted.keys())}")
        for table in actual.keys() & wanted.keys():
            if actual[table] != wanted[table]:
                errors.append(f"{table}: SQLite column, key, constraint or index signature differs from baseline")
        fk_errors = list(target.execute("PRAGMA foreign_key_check"))
        if fk_errors:
            errors.append(f"foreign_key_check found {len(fk_errors)} violation(s): {fk_errors[:10]}")
        return errors
    finally:
        target.close()
        expected.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path, help="SQLite file to inspect (opened read-only)")
    parser.add_argument("--expected-db", type=Path, help="compare with a disposable schema database generated by Alembic")
    parser.add_argument("--stage", choices=STAGE_REVISIONS, help="required migration stage for --expected-db")
    args = parser.parse_args()
    if args.expected_db is None or args.stage is None:
        parser.error("--expected-db and --stage are required; generate the expected DB using Alembic at that stage")
    try:
        errors = verify_against(args.database, args.expected_db, args.stage)
        if not errors:
            with sqlite3.connect("file:" + args.expected_db.resolve(strict=True).as_posix() + "?mode=ro", uri=True) as expected:
                revision = expected.execute("SELECT version_num FROM alembic_version").fetchone()[0]
            if revision != STAGE_REVISIONS[args.stage]:
                errors.append(f"expected DB revision {revision} does not match requested {args.stage} stage ({STAGE_REVISIONS[args.stage]})")
    except (OSError, sqlite3.Error) as exc:
        print(f"SCHEMA VERIFICATION FAILED: {exc}", file=sys.stderr)
        return 2
    if errors:
        print("SCHEMA VERIFICATION FAILED:")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"SCHEMA VERIFIED: {args.database.resolve()} (Alembic {args.stage}; no data changed)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
