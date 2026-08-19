from typing import Annotated

from fastapi import Depends

from app.items.models import Item
from app.items.repository.category import CategoryRepository, CategoryRepositoryDep
from app.items.repository.item import ItemRepository, ItemRepositoryDep
from app.items.schemas.item import ItemCreate, ItemListParams, ItemUpdate


class ItemService:
    def __init__(
        self, repository: ItemRepository, category_repository: CategoryRepository
    ):
        self.repository = repository
        self.category_repository = category_repository

    async def list_items(self, params: ItemListParams) -> tuple[list[Item], int]:
        filters = params.get_filters()
        items = await self.repository.list_as_records(
            limit=params.limit,
            offset=params.offset,
            sort_by=params.sort_by,
            search=params.q,
            filters=filters,
        )
        total = await self.repository.count(search=params.q, filters=filters)
        return items, total

    async def list_items_by_category(
        self, category_id: int, params: ItemListParams
    ) -> tuple[list[Item], int]:
        await self.category_repository.get_by_id(category_id)  # 404s if missing
        filters = [*params.get_filters(), ("category_id", "eq", category_id)]
        items = await self.repository.list_as_records(
            limit=params.limit,
            offset=params.offset,
            sort_by=params.sort_by,
            search=params.q,
            filters=filters,
        )
        total = await self.repository.count(search=params.q, filters=filters)
        return items, total

    async def get_item(self, item_id: int) -> Item:
        return await self.repository.get_by_id(item_id)

    async def create_item(self, data: ItemCreate) -> Item:
        await self.category_repository.get_by_id(data.category_id)
        item = await self.repository.create(Item(**data.model_dump()))
        # re-fetch through the eager-loading query so `category` isn't left
        # expired after create()'s refresh() and the response can read it
        return await self.repository.get_by_id(item.id)

    async def update_item(self, item_id: int, data: ItemUpdate) -> Item:
        item = await self.repository.get_by_id(item_id)
        update_data = data.model_dump(exclude_unset=True)
        if "category_id" in update_data:
            await self.category_repository.get_by_id(update_data["category_id"])
        for field, value in update_data.items():
            setattr(item, field, value)
        await self.repository.update(item)
        # same reasoning as create_item: refresh() leaves `category` expired
        return await self.repository.get_by_id(item_id)

    async def delete_item(self, item_id: int) -> None:
        await self.repository.get_by_id(item_id)  # raises NotFoundException if missing
        await self.repository.soft_delete_by_id(item_id)


def get_item_service(
    repository: ItemRepositoryDep, category_repository: CategoryRepositoryDep
) -> ItemService:
    return ItemService(repository, category_repository)


ItemServiceDep = Annotated[ItemService, Depends(get_item_service)]
