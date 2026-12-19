from typing import Any

from core.models import Model


class SystemSetting(Model):
    table_name = "system_settings"
    primary_key = "id"
    fillable = ["key_name", "key_value"]

    @classmethod
    def get(cls, db: Any, key: str, default: str = "") -> str:
        row = cls.find_one(db, {"key_name": key})
        return str(row.get("key_value", default)) if row else default
