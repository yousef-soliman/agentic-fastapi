from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.base.models import BaseModel


class Category(BaseModel):
    __tablename__ = "categories"

    name: Mapped[str] = mapped_column(String(255), unique=True)

    @classmethod
    def get_searchable_fields(cls) -> list[str]:
        return ["name"]
