import sqlite3
from pathlib import Path

SCHEMA_VERSION = 1


def open_index(path: str | Path) -> sqlite3.Connection:
    index_path = Path(path)
    index_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(index_path)
    try:
        migrate_index(connection)
    except BaseException:
        connection.close()
        raise
    return connection


def migrate_index(conn: sqlite3.Connection) -> None:
    version = int(conn.execute("PRAGMA user_version").fetchone()[0])
    if version >= SCHEMA_VERSION:
        return

    conn.execute("BEGIN IMMEDIATE")
    try:
        tables = {
            str(row[0])
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }
        if "codes" not in tables:
            conn.execute(
                """
                CREATE TABLE codes (
                    id INTEGER PRIMARY KEY,
                    file_path TEXT NOT NULL,
                    file_key TEXT NOT NULL,
                    page INTEGER NOT NULL,
                    fmt TEXT NOT NULL,
                    dmtx TEXT,
                    artikul TEXT,
                    gtin TEXT,
                    serial TEXT,
                    page_text TEXT,
                    crop_path TEXT,
                    indexed_at REAL NOT NULL
                )
                """
            )
        else:
            columns = {
                str(row[1])
                for row in conn.execute("PRAGMA table_info(codes)").fetchall()
            }
            if "artikul" not in columns:
                conn.execute("ALTER TABLE codes ADD COLUMN artikul TEXT")

        conn.execute("CREATE INDEX IF NOT EXISTS idx_codes_file ON codes(file_path)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_codes_gtin ON codes(gtin)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_codes_artikul ON codes(artikul)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_codes_serial ON codes(serial)")

        conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
    except BaseException:
        conn.rollback()
        raise
    else:
        conn.commit()


def search_index(
    conn: sqlite3.Connection, query: str, limit: int = 500
) -> list[dict[str, object]]:
    if not query or limit <= 0:
        return []

    escaped = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    pattern = f"%{escaped}%"
    cursor = conn.execute(
        """
        SELECT id, file_path, dmtx AS decoded_data, artikul, gtin, serial,
               page, fmt, page_text, crop_path
        FROM codes
        WHERE artikul LIKE ? ESCAPE '\\'
           OR gtin LIKE ? ESCAPE '\\'
           OR serial LIKE ? ESCAPE '\\'
           OR page_text LIKE ? ESCAPE '\\'
        ORDER BY file_path, id
        LIMIT ?
        """,
        (pattern, pattern, pattern, pattern, limit),
    )
    columns = [description[0] for description in cursor.description]
    return [dict(zip(columns, row, strict=True)) for row in cursor.fetchall()]
