---
name: asyncpg
description: asyncpg driver specifics for this project's Postgres connection — URL scheme, the greenlet requirement, PgBouncer transaction-pooling caveat, and native type mapping. Use when configuring the engine's connect_args, debugging a driver/connection-level error, or working with Postgres-specific column types (arrays, JSON/JSONB, UUID). For ORM/session mechanics, see the sqlalchemy skill.
---

# asyncpg in this project

[asyncpg](https://magicstack.github.io/asyncpg/) is the Postgres driver
underneath SQLAlchemy's async engine (`app/base/db/db.py`). This skill is
specifically about the driver — the ORM/session layer built on top of it is
covered by the `sqlalchemy` skill.

## Connection URL

The connection URL must use the `postgresql+asyncpg://` scheme:

```python
# DatabaseSettings.url, app/base/config.py
f"postgresql+asyncpg://{self.user}:{self.password}@{self.host}:{self.port}/{self.name}"
```

Plain `postgresql://` (which SQLAlchemy would otherwise resolve to
`psycopg2`, a *sync* driver) will not load the asyncpg dialect and will
break the async engine. If you ever need a second, sync-only connection
(e.g. for a one-off script using `psycopg`), give it its own explicit URL —
don't strip the `+asyncpg` suffix from `settings.database_url` and reuse it.

## `greenlet` is required

SQLAlchemy's async ORM needs `greenlet` installed to bridge lazy-loading and
other internals to the event loop, even though asyncpg itself is a native
async driver end-to-end. It's already declared in the `dev` dependency group
in `pyproject.toml` — if a fresh environment throws a `greenlet`-related
`MissingGreenlet` error, run `uv sync --group dev` rather than trying to
work around it.

## PgBouncer transaction pooling (not currently used, but a known gotcha)

If this project is ever deployed behind **PgBouncer in transaction pooling
mode**, asyncpg's prepared-statement cache breaks — pooled connections don't
guarantee the same physical Postgres connection between statements, so
cached prepared statements go stale. Disable the cache in that case:

```python
create_async_engine(settings.database_url, connect_args={"statement_cache_size": 0})
```

Don't add this pre-emptively — it has a real performance cost (no prepared
statement reuse) and there's no PgBouncer in this project's stack today.
Only add it if/when transaction-mode PgBouncer is actually introduced.

## Native type mapping

asyncpg maps several Postgres types natively (no manual serialization
needed on the Python side):

- Postgres arrays ↔ `sqlalchemy.ARRAY` / Python `list`
- `jsonb`/`json` ↔ `sqlalchemy.dialects.postgresql.JSONB`/`JSON` / Python
  `dict`/`list`
- `uuid` ↔ `sqlalchemy.dialects.postgresql.UUID` / Python `uuid.UUID`

Prefer these typed columns over storing JSON-as-text or UUID-as-string —
you lose native indexing/query support (e.g. `jsonb` containment operators,
`uuid` equality without string parsing) and pay unnecessary
serialize/deserialize overhead if you don't.

## Migrations also go through asyncpg

`alembic/env.py` uses `create_async_engine(settings.database_url)` +
`connection.run_sync(...)` — there's no separate sync driver/URL for
migrations to keep in sync with the app's runtime connection. Whatever you
change in `DatabaseSettings`/`settings.database_url` automatically applies
to both.

## Things to avoid

- Don't use a `postgresql://` or `postgresql+psycopg2://` URL anywhere in
  this codebase's runtime path — it silently drops async support.
- Don't add `connect_args={"statement_cache_size": 0}` unless PgBouncer
  transaction pooling is actually in the deployment — it's a real
  performance trade-off, not a safe default.
- Don't store arrays/JSON/UUIDs as plain `String` columns — use the native
  Postgres types so asyncpg handles the (de)serialization.
