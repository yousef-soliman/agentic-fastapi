from pydantic import BaseModel, ConfigDict, Field


class PaginatedListResponse[T](BaseModel):
    """Generic paginated list response for all models"""

    data: list[T] = Field(description="List of items")
    total_count: int = Field(description="Total number of items")
    limit: int | None = Field(None, description="Maximum number of items per page")
    offset: int | None = Field(None, description="Number of items skipped")

    model_config = ConfigDict(from_attributes=True)
