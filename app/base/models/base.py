from datetime import UTC, datetime

from sqlalchemy import DateTime, Integer
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    @classmethod
    def get_searchable_fields(cls) -> list[str]:
        return []

    @classmethod
    def get_exportable_fields(cls) -> list[str]:
        return []


class BaseMixin(Base):
    __abstract__ = True
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None)
    )
    last_update_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
        onupdate=lambda: datetime.now(UTC).replace(tzinfo=None),
    )
    archived_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True, index=True
    )


class BaseModel(BaseMixin):
    __abstract__ = True
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
