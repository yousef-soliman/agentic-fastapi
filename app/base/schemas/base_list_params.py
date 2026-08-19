from pydantic import BaseModel, Field


class BaseListParams(BaseModel):
    limit: int | None = Field(default=None, gt=0, le=100)
    offset: int | None = Field(default=None, ge=0)
    q: str | None = Field(
        None,
        description="Search query to filter records by name, email, or other fields",
    )
    sort_by: str | None = Field(
        None,
        description=(
            "Sort by field(s). Use comma for multiple fields, "
            "prefix with '-' for descending order"
        ),
    )

    def __str__(self) -> str:
        """Dynamic string representation for logging purposes"""
        params = []

        for field_name, field_value in self.model_dump(exclude_none=True).items():
            if field_name == "q":
                params.append(f"search='{field_value}'")
            else:
                params.append(f"{field_name}={field_value}")

        class_name = self.__class__.__name__
        return f"{class_name}({', '.join(params)})" if params else f"{class_name}()"

    def get_filters(self) -> list[tuple[str, str, object]]:
        """Override in subclasses to translate typed params into repository filters"""
        return []
