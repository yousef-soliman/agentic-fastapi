import logging
from abc import ABC
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any, cast

from sqlalchemy import Select, asc, delete, desc, distinct, func, or_, select, update
from sqlalchemy.engine import CursorResult
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute
from sqlalchemy.sql.selectable import Join

from app.base.exceptions import (
    AlreadyExistsException,
    DatabaseException,
    NotFoundException,
    ValidationException,
)
from app.base.models import BaseModel
from app.base.repositories.filter_operator import FilterOperator

logger = logging.getLogger(__name__)


class BaseRepository[T: BaseModel](ABC):
    """Base repository using abstract base class with model_class attribute.

    Extend `BaseRORepository[T]` for read-only access or `BaseRWRepository[T]`
    for full CRUD, and set `model_class` to the SQLAlchemy model. See AGENTS.md
    for the expected repository pattern.
    """

    model_class: type[T]

    def __init__(self, session: AsyncSession):
        self.session: AsyncSession = session

    def _apply_search_filter(
        self, query: Select[Any], search: str | None
    ) -> Select[Any]:
        """Apply search filters to query using OR conditions across searchable fields"""
        if search:
            search_term = f"%{search.lower()}%"
            searchable_fields = self.model_class.get_searchable_fields()
            if searchable_fields:
                conditions = []
                for field_name in searchable_fields:
                    field_attr = getattr(self.model_class, field_name)
                    conditions.append(func.lower(field_attr).like(search_term))
                query = query.where(or_(*conditions))
        return query

    def _validate_filter_field(self, field_name: str) -> None:
        """Validate that the field exists on the model"""
        if not hasattr(self.model_class, field_name):
            raise ValidationException(
                f"Invalid field name '{field_name}' "
                f"for model {self.model_class.__name__}"
            )

    def _resolve_filter_field(
        self,
        query,
        field_name: str,
    ) -> tuple[Any, Any]:
        """Resolve model or one-level relation filter field and apply required join."""
        if "." not in field_name:
            self._validate_filter_field(field_name)
            return query, getattr(self.model_class, field_name)

        relation_name, relation_field = field_name.split(".", 1)
        if "." in relation_field:
            raise ValidationException(
                f"Nested relation filters are not supported: '{field_name}'"
            )

        if not hasattr(self.model_class, relation_name):
            raise ValidationException(
                f"Invalid relation '{relation_name}' "
                f"for model {self.model_class.__name__}"
            )
        relation_attr = getattr(self.model_class, relation_name)
        if not isinstance(relation_attr, InstrumentedAttribute) or not hasattr(
            relation_attr.property, "mapper"
        ):
            raise ValidationException(
                f"Field '{relation_name}' is not a valid relation "
                f"on model {self.model_class.__name__}"
            )

        related_model = relation_attr.property.mapper.class_
        if not hasattr(related_model, relation_field):
            raise ValidationException(
                f"Invalid related field '{relation_field}' "
                f"on relation '{relation_name}'"
            )

        if not isinstance(query, Select):
            raise ValidationException(
                "Relation filters are only supported for SELECT queries"
            )
        if not self._is_relation_already_joined(query, relation_attr):
            query = query.join(relation_attr)

        return query, getattr(related_model, relation_field)

    def _extract_joined_from_clauses(self, from_clause: Any) -> list[Any]:
        """Recursively flatten joined FROM clauses."""
        if isinstance(from_clause, Join):
            return self._extract_joined_from_clauses(
                from_clause.left
            ) + self._extract_joined_from_clauses(from_clause.right)
        return [from_clause]

    def _is_relation_already_joined(
        self, query: Select[Any], relation_attr: InstrumentedAttribute
    ) -> bool:
        """Check whether the relation target is already in query FROM clauses."""
        target_selectable = relation_attr.property.mapper.persist_selectable
        for from_clause in query.get_final_froms():
            flattened = self._extract_joined_from_clauses(from_clause)
            if any(clause.compare(target_selectable) for clause in flattened):
                return True
        return False

    def _validate_filter_operator(self, operator: str) -> FilterOperator:
        """Validate and convert operator string to FilterOperator enum"""
        try:
            return FilterOperator(operator)
        except ValueError as e:
            valid_operators = FilterOperator.get_valid_operators()
            raise ValidationException(
                f"Invalid operator '{operator}'. Valid operators are: {valid_operators}"
            ) from e

    def _apply_filter_condition(
        self, field_attr: Any, operator: FilterOperator, field_value: object
    ) -> Any:
        """Apply a single filter condition based on operator"""
        operator_mapping = {
            FilterOperator.EQ: lambda attr, val: attr == val,
            FilterOperator.NE: lambda attr, val: attr != val,
            FilterOperator.LT: lambda attr, val: attr < val,
            FilterOperator.LTE: lambda attr, val: attr <= val,
            FilterOperator.GT: lambda attr, val: attr > val,
            FilterOperator.GTE: lambda attr, val: attr >= val,
            FilterOperator.IN: lambda attr, val: attr.in_(val),
            FilterOperator.NOT_IN: lambda attr, val: ~attr.in_(val),
            FilterOperator.LIKE: lambda attr, val: func.lower(attr).like(val),
            FilterOperator.NOT_LIKE: lambda attr, val: func.lower(attr).not_like(val),
            FilterOperator.IS_NULL: lambda attr, val: attr.is_(None),
            FilterOperator.IS_NOT_NULL: lambda attr, val: attr.is_not(None),
        }

        condition_func = operator_mapping[operator]
        return condition_func(field_attr, field_value)

    def _apply_archived_filter(self, query: Select[Any]) -> Select[Any]:
        """Apply archived filter to query if model has archived_at field"""
        if hasattr(self.model_class, "archived_at"):
            query = query.where(self.model_class.archived_at.is_(None))
        return query

    def _apply_filters(
        self, query: Any, filters: list[tuple[str, str, object]] | None
    ) -> Any:
        """Apply dynamic field filters to query"""
        if not filters:
            return query

        for field_name, operator_str, field_value in filters:
            try:
                operator = self._validate_filter_operator(operator_str)
                query, field_attr = self._resolve_filter_field(
                    query=query,
                    field_name=field_name,
                )
                condition = self._apply_filter_condition(
                    field_attr, operator, field_value
                )
                query = query.where(condition)
            except (ValidationException, DatabaseException):
                raise
            except Exception as e:
                logger.error(
                    f"Error applying filter {field_name} {operator_str} "
                    f"{field_value}: {e}"
                )
                raise DatabaseException(f"Error applying filter: {str(e)}") from e
        return query

    def _apply_sort_by(
        self, query: Select[Any], sort_by: list[str] | str | None
    ) -> Select[Any]:
        """Apply sorting to query"""
        if sort_by is None:
            return query

        if isinstance(sort_by, str):
            sort_by = sort_by.split(",")

        for field_name in sort_by:
            if field_name.startswith("-"):
                field_name = field_name[1:]
                direction = desc
            else:
                direction = asc
            field_attr = getattr(self.model_class, field_name)
            query = query.order_by(direction(field_attr))
        return query

    def _apply_pagination(
        self,
        query: Select[Any],
        limit: int | None = None,
        offset: int | None = None,
    ) -> Select[Any]:
        """Apply pagination to query"""
        if offset:
            query = query.offset(offset)

        if limit:
            query = query.limit(limit)

        return query

    def get_base_query(
        self,
        columns: list[Any] | None = None,
        include_archived: bool = False,
    ) -> Select[Any]:
        """
        Get a base query with archived filter applied by default.

        Args:
            columns: Optional list of specific columns to select
            include_archived: If True, includes archived records (defaults to False)

        Returns:
            Base query with archived filter applied
        """
        query = select(*columns) if columns else select(self.model_class)

        if not include_archived:
            query = self._apply_archived_filter(query)

        return query

    async def get_list_query(
        self,
        limit: int | None = None,
        offset: int | None = None,
        sort_by: str | None = None,
        search: str | None = None,
        filters: list[tuple[str, str, object]] | None = None,
        columns: list[Any] | None = None,
    ) -> Select[Any]:
        """Get a query for listing all records of the model with optional filtering"""
        query = self.get_base_query(columns)

        query = self._apply_search_filter(query, search)
        query = self._apply_filters(query, filters)
        query = self._apply_sort_by(query, sort_by)
        query = self._apply_pagination(query, limit, offset)

        return query

    async def list_as_records(
        self,
        limit: int | None = None,
        offset: int | None = None,
        sort_by: str | None = None,
        search: str | None = None,
        filters: list[tuple[str, str, object]] | None = None,
    ) -> list[T]:
        """List all records of the model with optional filtering"""
        query = await self.get_list_query(limit, offset, sort_by, search, filters)
        result = await self.session.execute(query)
        result = result.unique()
        return list(result.scalars().all())

    async def get_count_query(
        self,
        search: str | None = None,
        filters: list[tuple[str, str, object]] | None = None,
    ) -> Select:
        """Get the total count of records for the model with optional filtering"""
        # Apply filters to a base query first, then count
        query = select(func.count(distinct(self.model_class.id)))
        query = query.select_from(self.model_class)
        query = self._apply_archived_filter(query)

        query = self._apply_search_filter(query, search)
        query = self._apply_filters(query, filters)

        return query

    async def count(
        self,
        search: str | None = None,
        filters: list[tuple[str, str, object]] | None = None,
    ) -> int:
        """Get the total count of records for the model with optional filtering"""

        query = await self.get_count_query(search, filters)
        result = await self.session.execute(query)
        count_result = result.scalar()
        return count_result if count_result is not None else 0

    async def get_by_id(self, id: int) -> T:
        """Get a single record by ID

        Raises:
            NotFoundException: If record with the given ID is not found
        """
        query = self.get_base_query()
        query = query.where(self.model_class.id == id)
        result = await self.session.execute(query)
        result = result.unique()
        record = result.scalar_one_or_none()

        if record is None:
            raise NotFoundException(
                f"{self.model_class.__name__} with ID {id} not found"
            )

        return record


class BaseRORepository[T: BaseModel](BaseRepository[T]): ...


class BaseRWRepository[T: BaseModel](BaseRepository[T]):
    async def create(self, model_instance: T) -> T:
        """Create a new record."""
        try:
            self.session.add(model_instance)
            await self.session.flush()
            await self.session.refresh(model_instance)
            return model_instance
        except IntegrityError as e:
            if (
                "unique constraint" in str(e).lower()
                or "duplicate key" in str(e).lower()
            ):
                raise AlreadyExistsException("Resource already exists") from e
            raise DatabaseException(f"Database integrity error: {str(e)}") from e
        except SQLAlchemyError as e:
            raise DatabaseException(f"Database error during create: {str(e)}") from e

    async def bulk_insert(
        self, model_instances: Sequence[T], batch_size: int = 1000
    ) -> Sequence[T]:
        """
        Bulk insert multiple records efficiently

        Args:
            model_instances: List of model instances to insert
            batch_size: Number of records to insert in each batch

        Returns:
            list of created model instances with IDs
        """
        if not model_instances:
            return []

        try:
            created_instances: list[T] = []

            # Process in batches to avoid memory issues with large datasets
            for i in range(0, len(model_instances), batch_size):
                batch = model_instances[i : i + batch_size]

                # Add all instances in the batch
                self.session.add_all(batch)

                created_instances.extend(batch)
            await self.session.flush()
            return created_instances
        except IntegrityError as e:
            if (
                "unique constraint" in str(e).lower()
                or "duplicate key" in str(e).lower()
            ):
                raise AlreadyExistsException(
                    "One or more resources already exist"
                ) from e
            raise DatabaseException(
                f"Database integrity error during bulk insert: {str(e)}"
            ) from e
        except SQLAlchemyError as e:
            raise DatabaseException(
                f"Database error during bulk insert: {str(e)}"
            ) from e

    async def update(self, model_instance: T) -> T:
        """Update an existing record"""
        try:
            self.session.add(
                model_instance
            )  # stage changes (optional if already attached)
            await self.session.flush()  # send UPDATE to DB
            await self.session.refresh(model_instance)  # reload updated values
            return model_instance
        except IntegrityError as e:
            if (
                "unique constraint" in str(e).lower()
                or "duplicate key" in str(e).lower()
            ):
                raise AlreadyExistsException(
                    "Resource with these values already exists"
                ) from e
            raise DatabaseException(
                f"Database integrity error during update: {str(e)}"
            ) from e
        except SQLAlchemyError as e:
            raise DatabaseException(f"Database error during update: {str(e)}") from e

    async def delete(
        self,
        filters: list[tuple[str, str, object]] | None = None,
    ):
        """Delete records based on filters"""
        try:
            query = delete(self.model_class)
            query = self._apply_filters(query, filters)
            await self.session.execute(query)
        except SQLAlchemyError as e:
            raise DatabaseException(f"Database error during delete: {str(e)}") from e

    async def delete_by_id(self, id: int):
        """Hard delete a record by ID"""
        await self.delete([("id", "eq", id)])

    async def soft_delete(
        self,
        filters: list[tuple[str, str, object]] | None = None,
    ):
        """Soft delete records by setting archived_at timestamp"""
        try:
            archived_timestamp = datetime.now(UTC).replace(tzinfo=None)
            query = update(self.model_class).values(archived_at=archived_timestamp)
            query = self._apply_filters(query, filters)
            result = cast(CursorResult, await self.session.execute(query))
            return result.rowcount
        except SQLAlchemyError as e:
            raise DatabaseException(
                f"Database error during soft delete: {str(e)}"
            ) from e

    async def soft_delete_by_id(self, id: int):
        """Soft delete a record by ID"""
        return await self.soft_delete([("id", "eq", id)])

    async def restore(
        self,
        filters: list[tuple[str, str, object]] | None = None,
    ):
        """Restore soft deleted records by setting archived_at to null"""
        try:
            query = update(self.model_class).values(archived_at=None)
            query = self._apply_filters(query, filters)
            result = cast(CursorResult, await self.session.execute(query))
            return result.rowcount
        except SQLAlchemyError as e:
            raise DatabaseException(f"Database error during restore: {str(e)}") from e

    async def restore_by_id(self, id: int):
        """Restore a soft deleted record by ID"""
        return await self.restore([("id", "eq", id)])
