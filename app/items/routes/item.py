from typing import Annotated, Any

from fastapi import APIRouter, Query, status

from app.base.schemas.base import PaginatedListResponse
from app.items.schemas.item import ItemCreate, ItemListParams, ItemResponse, ItemUpdate
from app.items.services.item import ItemServiceDep

item_router = APIRouter(prefix="/items", tags=["items"])


@item_router.get("", response_model=PaginatedListResponse[ItemResponse])
async def list_items(
    service: ItemServiceDep, params: Annotated[ItemListParams, Query()]
) -> Any:
    items, total = await service.list_items(params)
    return PaginatedListResponse(
        data=items, total_count=total, limit=params.limit, offset=params.offset
    )


@item_router.get("/{item_id}", response_model=ItemResponse)
async def get_item(item_id: int, service: ItemServiceDep) -> Any:
    return await service.get_item(item_id)


@item_router.post("", status_code=status.HTTP_201_CREATED, response_model=ItemResponse)
async def create_item(data: ItemCreate, service: ItemServiceDep) -> Any:
    return await service.create_item(data)


@item_router.patch("/{item_id}", response_model=ItemResponse)
async def update_item(item_id: int, data: ItemUpdate, service: ItemServiceDep) -> Any:
    return await service.update_item(item_id, data)


@item_router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_item(item_id: int, service: ItemServiceDep) -> None:
    await service.delete_item(item_id)
