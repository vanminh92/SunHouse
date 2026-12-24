import os
import re
import pyodbc

SQL_DRIVER = os.getenv("SUNHOUSE_SQL_DRIVER", "ODBC Driver 17 for SQL Server")
SQL_SERVER = os.getenv("SUNHOUSE_SQL_SERVER", "QuanOwO")
SQL_DATABASE = os.getenv("SUNHOUSE_SQL_DATABASE", "SunHouse_DienMayXanh")
SQL_UID = os.getenv("SUNHOUSE_SQL_UID", "")
SQL_PWD = os.getenv("SUNHOUSE_SQL_PWD", "")

if SQL_UID:
    CONN_STR = (
        f"DRIVER={{{SQL_DRIVER}}};"
        f"SERVER={SQL_SERVER};"
        f"DATABASE={SQL_DATABASE};"
        f"UID={SQL_UID};PWD={SQL_PWD};"
        "TrustServerCertificate=yes;"
    )
else:
    CONN_STR = (
        f"DRIVER={{{SQL_DRIVER}}};"
        f"SERVER={SQL_SERVER};"
        f"DATABASE={SQL_DATABASE};"
        "Trusted_Connection=yes;"
        "TrustServerCertificate=yes;"
    )


def get_conn() -> pyodbc.Connection:
    return pyodbc.connect(CONN_STR, autocommit=False)


def clean_sql_error(exc: Exception) -> str:
    """Trích xuất thông báo lỗi tiếng Việt gọn gàng từ pyodbc / SQL Server THROW."""
    raw = str(exc)
    if isinstance(exc, pyodbc.Error) and len(exc.args) >= 2:
        raw = str(exc.args[1])
    # Bỏ tiền tố [Microsoft][ODBC Driver 17 for SQL Server][SQL Server]
    m = re.search(r"\[SQL Server\](.+?)(?:\s*\(\d+\)\s*\([^)]+\))?$", raw, re.S)
    if m:
        return m.group(1).strip()
    return raw.strip()
