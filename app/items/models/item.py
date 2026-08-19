from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.base.models import BaseModel
from app.items.models.category import Category


class Item(BaseModel):
    __tablename__ = "items"

    name: Mapped[str] = mapped_column(String(255))
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"))

    category: Mapped[Category] = relationship(Category)

    @classmethod
    def get_searchable_fields(cls) -> list[str]:
        return ["name"]
