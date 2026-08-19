from typing import Annotated, Any

from fastapi import Depends
from sqlalchemy import Select
from sqlalchemy.orm import selectinload

from app.base.db.db import SessionDep
from app.base.repositories.base import BaseRWRepository
from app.items.models import Item


class ItemRepository(BaseRWRepository[Item]):
    model_class = Item

    def get_base_query(
        self,
        columns: list[Any] | None = None,
        include_archived: bool = False,
    ) -> Select[Any]:
        """Eager-load the category relation so responses never trigger a lazy load."""
        query = super().get_base_query(columns, include_archived)
        if columns is None:
            query = query.options(selectinload(Item.category))
        return query


def get_item_repository(session: SessionDep) -> ItemRepository:
    return ItemRepository(session)


ItemRepositoryDep = Annotated[ItemRepository, Depends(get_item_repository)]
