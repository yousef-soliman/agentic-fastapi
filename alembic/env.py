import asyncio

from sqlalchemy.ext.asyncio import create_async_engine

from alembic import context

# Import every domain module's models package here so they register with
# Base.metadata before autogenerate runs.
from app.base.config import settings
from app.base.models import Base
from app.items.models import Category, Item  # noqa: F401

target_metadata = Base.metadata


def include_name(name, type_, parent_names):
    if type_ == "table":
        return name in target_metadata.tables
    return True


def include_object(object, name, type_, reflected, compare_to):
    return not (type_ == "table" and object.info.get("is_view"))


def do_run_migrations(connection):
    context.configure(
        compare_type=True,
        dialect_opts={"paramstyle": "named"},
        connection=connection,
        target_metadata=target_metadata,
        include_name=include_name,
        include_object=include_object,
        include_schemas=True,
        version_table_schema=target_metadata.schema,
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online():
    connectable = create_async_engine(settings.database_url)

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)


asyncio.run(run_migrations_online())
