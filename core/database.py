"""AvnoraPy Core - Isolated SQLite QueryBuilder."""
import sqlite3
from typing import Any


class QueryBuilder:
    def __init__(self, conn: sqlite3.Connection, table: str) -> None:
        self._conn = conn
        self._table = table
        self._wheres: list[str] = []
        self._params: list[Any] = []
        self._limit: int = 0

    def where(self, col: str, val: Any, op: str = "=") -> "QueryBuilder":
        self._wheres.append(f"{col} {op} ?")
        self._params.append(val)
        return self

    def limit(self, n: int) -> "QueryBuilder":
        self._limit = n
        return self

    def insert(self, data: dict[str, Any]) -> int:
        cols = ", ".join(data.keys())
        ph = ", ".join(["?"] * len(data))
        cur = self._conn.execute(f"INSERT INTO {self._table} ({cols}) VALUES ({ph})", list(data.values()))
        self._conn.commit()
        return cur.lastrowid or 0

    def get(self) -> list[dict[str, Any]]:
        sql = f"SELECT * FROM {self._table}"
        if self._wheres:
            sql += " WHERE " + " AND ".join(self._wheres)
        if self._limit > 0:
            sql += f" LIMIT {self._limit}"
        cur = self._conn.execute(sql, self._params)
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]

    def first(self) -> dict[str, Any] | None:
        rows = self.limit(1).get()
        return rows[0] if rows else None

    def count(self) -> int:
        sql = f"SELECT COUNT(*) FROM {self._table}"
        if self._wheres:
            sql += " WHERE " + " AND ".join(self._wheres)
        return int(self._conn.execute(sql, self._params).fetchone()[0])

    def update(self, data: dict[str, Any]) -> int:
        sets = ", ".join(f"{k} = ?" for k in data.keys())
        sql = f"UPDATE {self._table} SET {sets}"
        params = list(data.values())
        if self._wheres:
            sql += " WHERE " + " AND ".join(self._wheres)
            params.extend(self._params)
        cur = self._conn.execute(sql, params)
        self._conn.commit()
        return cur.rowcount

    def delete(self) -> int:
        sql = f"DELETE FROM {self._table}"
        if self._wheres:
            sql += " WHERE " + " AND ".join(self._wheres)
        cur = self._conn.execute(sql, self._params)
        self._conn.commit()
        return cur.rowcount


class Database:
    def __init__(self, path: str = ":memory:") -> None:
        self.conn = sqlite3.connect(path)

    def table(self, name: str) -> QueryBuilder:
        return QueryBuilder(self.conn, name)

    def execute(self, sql: str, params: list[Any] | None = None) -> None:
        self.conn.execute(sql, params or [])
        self.conn.commit()
