from typing import Annotated

from fastapi import Depends

from app.base.db.db import SessionDep
from app.base.repositories.base import BaseRWRepository
from app.items.models import Category


class CategoryRepository(BaseRWRepository[Category]):
    model_class = Category


def get_category_repository(session: SessionDep) -> CategoryRepository:
    return CategoryRepository(session)


CategoryRepositoryDep = Annotated[CategoryRepository, Depends(get_category_repository)]
