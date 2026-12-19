"""AvnoraPy Core - Database Migrator (runs migrations/*.py against Database)."""
import importlib.util
from pathlib import Path
from .database import Database


class Migrator:
    def __init__(self, db: Database, migrations_dir: str | Path) -> None:
        self.db = db
        self.migrations_dir = Path(migrations_dir)
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS migrations (id INTEGER PRIMARY KEY AUTOINCREMENT, migration VARCHAR(255) NOT NULL UNIQUE, applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)"
        )

    def applied(self) -> list[str]:
        rows = self.db.conn.execute("SELECT migration FROM migrations ORDER BY id ASC").fetchall()
        return [r[0] for r in rows]

    def _load(self, path: Path):
        spec = importlib.util.spec_from_file_location(path.stem, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def migrate(self) -> list[str]:
        if not self.migrations_dir.exists():
            return []
        done = set(self.applied())
        ran: list[str] = []
        for path in sorted(self.migrations_dir.glob("m*.py")):
            if path.name in done:
                continue
            mod = self._load(path)
            if hasattr(mod, "up"):
                mod.up(self.db)
            self.db.execute("INSERT INTO migrations (migration) VALUES (?)", [path.name])
            ran.append(path.name)
        return ran

    def rollback(self) -> str | None:
        done = self.applied()
        if not done:
            return None
        last = done[-1]
        path = self.migrations_dir / last
        if path.exists():
            mod = self._load(path)
            if hasattr(mod, "down"):
                mod.down(self.db)
        self.db.execute("DELETE FROM migrations WHERE migration = ?", [last])
        return last
