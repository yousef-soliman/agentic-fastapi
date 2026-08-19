---
name: sqlalchemy
description: SQLAlchemy 2.0 async ORM mechanics in this project — session/engine lifecycle and commit boundaries in app/base/db/, Alembic migrations, and testing with a mocked session. Use whenever touching app/base/db/, adding/changing a model's migration, or debugging a session/transaction issue. For the asyncpg driver specifically, see the asyncpg skill; for the BaseModel/BaseRepository method API, see base-model/base-repository.
---

# SQLAlchemy (async ORM) in this project

The ORM layer is **SQLAlchemy 2.0's async API** (`sqlalchemy.ext.asyncio`),
used in the typed `Mapped`/`mapped_column` declarative style throughout —
never the legacy `Column`/`declarative_base()`/sync `Session` style.

## Where things live

- `app/base/db/db.py` — the engine, session factory, and the two ways to get
  a session (`get_session` for requests, `get_session_context` for scripts).
- `app/base/models/` / `app/base/repositories/` — the ORM model/repository
  base classes built on top of this session layer (see the `base-model` and
  `base-repository` skills for those).
- `alembic/env.py` / `alembic.ini` — migrations, run against `Base.metadata`.

Don't add a second engine or session factory anywhere else in the codebase —
everything goes through `app/base/db/db.py`.

## Session lifecycle

```python
# app/base/db/db.py
engine = create_async_engine(settings.database_url, echo=settings.debug)
AsyncSessionFactory = async_sessionmaker(engine, autocommit=False, autoflush=False)

async def get_session() -> AsyncGenerator[AsyncSession]:
    async with AsyncSessionFactory() as session:
        try:
            yield session
            await session.commit()   # only on success
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

SessionDep = Annotated[AsyncSession, Depends(get_session)]
```

- **One engine, created once at import time** from `settings.database_url`
  (`app/base/config.py`) — never create an engine per-request or
  per-repository.
- **The commit boundary is `get_session`, not your code.** A route/service/
  repository calls `session.flush()` (to get generated IDs, trigger
  `onupdate`, etc. without ending the transaction) — never
  `session.commit()` or `session.rollback()` directly. `get_session` commits
  once the request finishes successfully and rolls back on any exception.
  This is why `BaseRWRepository.create()`/`.update()` use `flush()` +
  `refresh()`, not `commit()`.
- **Use `SessionDep` in every route/dependency that needs a session**:
  `def route(session: SessionDep): ...` — see the `fastapi` skill's
  `Annotated` dependency-alias convention, which this is an instance of.
- **`get_session_context()`** is the async-context-manager equivalent for
  code that runs outside a request (a one-off script, a cron job) — same
  commit/rollback/close semantics, used as
  `async with get_session_context() as session: ...`.

## Adding a model (migration workflow)

1. Create the model under `app/<domain>/models/`, extending `BaseModel` (see
   the `base-model` skill for how).
2. Import it in `alembic/env.py` (see the comment block there) so
   `Base.metadata` — and therefore autogenerate — knows about it.
3. `make migrate-create name=add_<domain>_table`, review the generated file,
   then `make migrate`.
4. Create the matching repository under `app/<domain>/repository/` (see the
   `base-repository` skill).

(Full domain-module scaffolding — routes, schemas, services — is in
AGENTS.md's "adding a new domain module" section; this is just the DB slice.)

## Testing

Unit tests mock the session rather than hitting a real database — see the
repo-root `conftest.py`'s `mock_async_session` fixture (shared with every
module's `app/<domain>/tests/` via pytest's conftest inheritance)
(`AsyncMock(spec=AsyncSession)` with `execute`/`flush`/`refresh`/`commit`/
`rollback`/`close` pre-mocked). Pass it into a repository under test
(`ItemRepository(mock_async_session)`) and assert on calls, or mock the
repository itself (`Mock(spec=ItemRepository)`) when testing a service/route
that depends on it. Don't spin up a real Postgres for unit tests; that's
what integration/e2e tests (if added later) are for.

## Things to avoid

- Don't call `session.commit()` or `session.rollback()` inside a repository
  or service — that's `get_session`'s job. Use `flush()` when you need
  DB-generated values (IDs, `onupdate` timestamps) mid-transaction.
- Don't create a new `AsyncSession`/engine anywhere outside
  `app/base/db/db.py` — inject `SessionDep` (routes) or use
  `get_session_context()` (scripts).
- Don't use legacy SQLAlchemy 1.x style (`Column`, `declarative_base()`,
  sync `Session`) — this codebase is 2.0-style async throughout.
- Don't forget to import a new model in `alembic/env.py` — if you don't,
  `--autogenerate` silently won't see its table and won't generate a
  migration for it.
