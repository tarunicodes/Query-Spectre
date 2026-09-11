"""Oracle connection, schema discovery, and read-only query execution."""

import os
from typing import Any

import oracledb
from dotenv import load_dotenv

load_dotenv()


def _required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def get_connection() -> oracledb.Connection:
    """Create a connection using the SID-style local Oracle configuration."""
    client_dir = os.getenv("ORACLE_CLIENT_LIB_DIR")
    if client_dir:
        try:
            oracledb.init_oracle_client(lib_dir=client_dir)
        except oracledb.ProgrammingError as exc:
            if "DPY-2017" not in str(exc):
                raise
    host = os.getenv("ORACLE_HOST", "localhost")
    port = int(os.getenv("ORACLE_PORT", "1521"))
    sid = os.getenv("ORACLE_SID", "xe")
    dsn = oracledb.makedsn(host, port, sid=sid)
    return oracledb.connect(
        user=_required_env("ORACLE_USER"),
        password=_required_env("ORACLE_PASSWORD"),
        dsn=dsn,
    )


def check_connection() -> tuple[bool, str]:
    try:
        with get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1 FROM dual")
                cursor.fetchone()
        return True, "Connected to Oracle"
    except Exception as exc:
        return False, str(exc)


def get_schema() -> str:
    """Return the current user's tables and columns from Oracle metadata."""
    query = """
        SELECT table_name, column_name, data_type
        FROM user_tab_columns
        ORDER BY table_name, column_id
    """
    tables: dict[str, list[str]] = {}
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query)
            for table_name, column_name, data_type in cursor:
                tables.setdefault(table_name, []).append(
                    f"{column_name} ({data_type})"
                )
    return "\n".join(
        f"{table}: {', '.join(columns)}" for table, columns in tables.items()
    )


def execute_query(sql: str, max_rows: int = 200) -> dict[str, Any]:
    """Execute a validated SELECT and return column names plus bounded rows."""
    normalized_sql = sql.strip().rstrip(";").strip()
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(normalized_sql)
            columns = [description[0] for description in cursor.description or []]
            rows = cursor.fetchmany(max_rows)
    return {"columns": columns, "rows": [list(row) for row in rows], "truncated": len(rows) == max_rows}