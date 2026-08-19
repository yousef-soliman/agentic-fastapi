from typing import Annotated

from fastapi import Depends

from app.items.models import Category
from app.items.repository.category import CategoryRepository, CategoryRepositoryDep
from app.items.schemas.category import (
    CategoryCreate,
    CategoryListParams,
    CategoryUpdate,
)


class CategoryService:
    def __init__(self, repository: CategoryRepository):
        self.repository = repository

    async def list_categories(
        self, params: CategoryListParams
    ) -> tuple[list[Category], int]:
        filters = params.get_filters()
        categories = await self.repository.list_as_records(
            limit=params.limit,
            offset=params.offset,
            sort_by=params.sort_by,
            search=params.q,
            filters=filters,
        )
        total = await self.repository.count(search=params.q, filters=filters)
        return categories, total

    async def get_category(self, category_id: int) -> Category:
        return await self.repository.get_by_id(category_id)

    async def create_category(self, data: CategoryCreate) -> Category:
        return await self.repository.create(Category(**data.model_dump()))

    async def update_category(self, category_id: int, data: CategoryUpdate) -> Category:
        category = await self.repository.get_by_id(category_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(category, field, value)
        return await self.repository.update(category)

    async def delete_category(self, category_id: int) -> None:
        # raises NotFoundException if missing
        await self.repository.get_by_id(category_id)
        await self.repository.soft_delete_by_id(category_id)


def get_category_service(repository: CategoryRepositoryDep) -> CategoryService:
    return CategoryService(repository)


CategoryServiceDep = Annotated[CategoryService, Depends(get_category_service)]
