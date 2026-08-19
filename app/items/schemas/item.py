from pydantic import BaseModel, ConfigDict, Field

from app.base.schemas.base_list_params import BaseListParams
from app.items.schemas.category import CategoryResponse


class ItemCreate(BaseModel):
    name: str = Field(max_length=255)
    category_id: int


class ItemUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=255)
    category_id: int | None = None


class ItemResponse(BaseModel):
    id: int
    name: str
    category: CategoryResponse

    model_config = ConfigDict(from_attributes=True)


class ItemListParams(BaseListParams):
    def get_filters(self) -> list[tuple[str, str, object]]:
        return []
