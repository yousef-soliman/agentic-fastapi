from typing import Annotated, Any

from fastapi import APIRouter, Query, status

from app.base.schemas.base import PaginatedListResponse
from app.items.schemas.category import (
    CategoryCreate,
    CategoryListParams,
    CategoryResponse,
    CategoryUpdate,
)
from app.items.schemas.item import ItemListParams, ItemResponse
from app.items.services.category import CategoryServiceDep
from app.items.services.item import ItemServiceDep

category_router = APIRouter(prefix="/categories", tags=["items"])


@category_router.get("", response_model=PaginatedListResponse[CategoryResponse])
async def list_categories(
    service: CategoryServiceDep, params: Annotated[CategoryListParams, Query()]
) -> Any:
    categories, total = await service.list_categories(params)
    return PaginatedListResponse(
        data=categories, total_count=total, limit=params.limit, offset=params.offset
    )


@category_router.get("/{category_id}", response_model=CategoryResponse)
async def get_category(category_id: int, service: CategoryServiceDep) -> Any:
    return await service.get_category(category_id)


@category_router.post(
    "", status_code=status.HTTP_201_CREATED, response_model=CategoryResponse
)
async def create_category(data: CategoryCreate, service: CategoryServiceDep) -> Any:
    return await service.create_category(data)


@category_router.patch("/{category_id}", response_model=CategoryResponse)
async def update_category(
    category_id: int, data: CategoryUpdate, service: CategoryServiceDep
) -> Any:
    return await service.update_category(category_id, data)


@category_router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category(category_id: int, service: CategoryServiceDep) -> None:
    await service.delete_category(category_id)


@category_router.get(
    "/{category_id}/items", response_model=PaginatedListResponse[ItemResponse]
)
async def list_category_items(
    category_id: int,
    service: ItemServiceDep,
    params: Annotated[ItemListParams, Query()],
) -> Any:
    items, total = await service.list_items_by_category(category_id, params)
    return PaginatedListResponse(
        data=items, total_count=total, limit=params.limit, offset=params.offset
    )
