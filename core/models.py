"""AvnoraPy Core - Base Model (mirrors AvnoraPHP DbModel)."""
from typing import Any


class Model:
    table_name = ""
    primary_key = "id"
    fillable: list[str] = []

    def __init__(self, db: Any, attrs: dict[str, Any] | None = None) -> None:
        self.db = db
        for key, val in (attrs or {}).items():
            setattr(self, key, val)

    @classmethod
    def query(cls, db: Any):
        return db.table(cls.table_name)

    @classmethod
    def create(cls, db: Any, data: dict[str, Any]):
        return cls.query(db).insert(data)

    @classmethod
    def all(cls, db: Any):
        return cls.query(db).get()

    @classmethod
    def find(cls, db: Any, pk: Any):
        return cls.query(db).where(cls.primary_key, pk).first()

    @classmethod
    def find_one(cls, db: Any, where: dict[str, Any]):
        q = cls.query(db)
        for col, val in where.items():
            q.where(col, val)
        return q.first()

    @classmethod
    def find_or_fail(cls, db: Any, pk: Any):
        row = cls.find(db, pk)
        if row is None:
            raise LookupError(f"{cls.__name__} not found.")
        return row

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if k != "db"}

    def save(self) -> Any:
        data = self.to_dict()
        pk = data.pop(self.primary_key, None)
        if not pk:
            pk = self.query(self.db).insert(data)
            setattr(self, self.primary_key, pk)
            return self
        self.query(self.db).where(self.primary_key, pk).update(data)
        return self

    def delete(self) -> Any:
        return self.query(self.db).where(self.primary_key, getattr(self, self.primary_key)).delete()
