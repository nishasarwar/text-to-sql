"""
schema_extractor.py
Reads the SQLite database and produces rich text descriptions of each
table + column that will be embedded into ChromaDB.
"""

import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import List

from config import settings


@dataclass
class ColumnInfo:
    name: str
    dtype: str
    nullable: bool
    is_pk: bool
    foreign_key: str | None = None  # "other_table.other_col" or None


@dataclass
class TableInfo:
    name: str
    columns: List[ColumnInfo]
    sample_values: dict  # col_name -> [val, val, val]
    row_count: int


def extract_schema(db_path: Path | None = None) -> List[TableInfo]:
    db_path = db_path or settings.DB_PATH
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    # all user tables
    tables = [
        r["name"]
        for r in cur.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
    ]

    # build foreign key map: {table: {col: "ref_table.ref_col"}}
    fk_map: dict[str, dict[str, str]] = {}
    for table in tables:
        fk_map[table] = {}
        for fk in cur.execute(f"PRAGMA foreign_key_list({table})").fetchall():
            fk_map[table][fk["from"]] = f"{fk['table']}.{fk['to']}"

    results: List[TableInfo] = []
    for table in tables:
        cols_raw = cur.execute(f"PRAGMA table_info({table})").fetchall()
        columns = [
            ColumnInfo(
                name=c["name"],
                dtype=c["type"],
                nullable=not c["notnull"],
                is_pk=bool(c["pk"]),
                foreign_key=fk_map[table].get(c["name"]),
            )
            for c in cols_raw
        ]

        # sample up to 3 distinct non-null values per column
        sample_values: dict[str, list] = {}
        for col in columns:
            rows = cur.execute(
                f"SELECT DISTINCT {col.name} FROM {table} "
                f"WHERE {col.name} IS NOT NULL LIMIT 3"
            ).fetchall()
            sample_values[col.name] = [r[0] for r in rows]

        row_count = cur.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]

        results.append(TableInfo(table, columns, sample_values, row_count))

    conn.close()
    return results


# ── human-readable text representations (these get embedded) ─────────────────

def table_to_text(t: TableInfo) -> str:
    """
    Converts a TableInfo into a rich natural-language + SQL-style description.
    This text is what gets embedded and retrieved at query time.
    """
    lines = [
        f"Table: {t.name} ({t.row_count} rows)",
        f"Columns:",
    ]
    for col in t.columns:
        parts = [f"  - {col.name} ({col.dtype})"]
        if col.is_pk:
            parts.append("[PRIMARY KEY]")
        if col.foreign_key:
            parts.append(f"[FK → {col.foreign_key}]")
        if not col.nullable:
            parts.append("[NOT NULL]")
        samples = t.sample_values.get(col.name, [])
        if samples:
            parts.append(f"| e.g. {samples}")
        lines.append(" ".join(parts))

    # JOIN hints — helps LLM know how to connect tables
    fk_cols = [c for c in t.columns if c.foreign_key]
    if fk_cols:
        lines.append("Relationships:")
        for col in fk_cols:
            ref_table = col.foreign_key.split(".")[0]
            lines.append(
                f"  - {t.name}.{col.name} → {col.foreign_key} "
                f"(JOIN {t.name} ON {t.name}.{col.name} = {col.foreign_key})"
            )

    return "\n".join(lines)


def get_full_schema_text(db_path: Path | None = None) -> str:
    """Returns the complete schema as a single string (used in prompts)."""
    tables = extract_schema(db_path)
    return "\n\n".join(table_to_text(t) for t in tables)


if __name__ == "__main__":
    print(get_full_schema_text())
