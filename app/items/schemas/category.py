from pydantic import BaseModel, ConfigDict, Field

from app.base.schemas.base_list_params import BaseListParams


class CategoryCreate(BaseModel):
    name: str = Field(max_length=255)


class CategoryUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=255)


class CategoryResponse(BaseModel):
    id: int
    name: str

    model_config = ConfigDict(from_attributes=True)


class CategoryListParams(BaseListParams):
    def get_filters(self) -> list[tuple[str, str, object]]:
        return []
