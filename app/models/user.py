from typing import Any

from core.models import Model


class User(Model):
    table_name = "users"
    primary_key = "id"
    fillable = ["uuid", "email", "username", "password", "first_name", "last_name", "status"]

    @classmethod
    def find_by_email(cls, db: Any, email: str):
        return cls.find_one(db, {"email": email})

    @classmethod
    def find_by_username(cls, db: Any, username: str):
        return cls.find_one(db, {"username": username})

    def display_name(self) -> str:
        return " ".join(p for p in [getattr(self, "first_name", ""), getattr(self, "last_name", "")] if p)
