from enum import Enum


class FilterOperator(Enum):
    # Equality operators
    EQ = "eq"  # Equal to
    NE = "ne"  # Not equal to

    # Comparison operators
    LT = "lt"  # Less than
    LTE = "lte"  # Less than or equal to
    GT = "gt"  # Greater than
    GTE = "gte"  # Greater than or equal to

    # Collection operators
    IN = "in"  # Value is in collection
    NOT_IN = "not_in"  # Value is not in collection

    # String matching operators
    LIKE = "like"  # SQL LIKE pattern matching (case-insensitive)
    NOT_LIKE = "not_like"  # SQL NOT LIKE pattern matching (case-insensitive)

    # Null checking operators
    IS_NULL = "is_null"  # Field is NULL
    IS_NOT_NULL = "is_not_null"  # Field is not NULL

    @classmethod
    def get_valid_operators(cls) -> list[str]:
        """Return a list of all valid operator string values."""
        return [op.value for op in cls]

    def __str__(self) -> str:
        """Return the string value of the operator."""
        return self.value
