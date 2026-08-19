---
name: crud-module
description: Scaffold full CRUD for a new domain module (model, repository, schemas, service, routes, wiring, tests) end-to-end, add another model to an existing module, or audit an existing app/<domain>/ module and fill in whatever CRUD pieces it's missing. A module is not 1:1 with a model — it can hold several related models. Use whenever asked to add CRUD, create a new resource/entity, build out a domain module, add a model to an existing module, or check what an existing module is missing.
---

# Scaffolding CRUD for a domain module

This is the orchestrator skill: it ties together `base-model`,
`base-repository`, `base-module`, `sqlalchemy`, and `fastapi` into one
concrete, ordered recipe for building (or completing) a domain module's full
CRUD surface — model → repository → schemas → service → routes → wiring →
tests. Load those skills for the *why*; this one is the *how*, end to end,
with a single worked example (`items`/`Item`) threaded through every layer.

Every code sample below is verified working (built, type-checked, linted,
and exercised with passing tests against this exact template) — copy the
pattern, not just the shape.

## Step 0: decide — new module, new model in an existing module, or audit?

A **module** (`app/<domain>/`) is not 1:1 with a **model** — one module can
hold several related models (e.g. `app/items/` with both `Item` and
`ItemCategory`). The checklist below is per-model; a module with N models
has N rows to check, not one.

**Module doesn't exist yet** → do Steps 1–7 in order, creating every file,
for the first model.

**Module exists, adding a new model to it** → same Steps 1–7, but only for
the new model's files; don't touch the existing model's files. See
"Multiple models in one module" below for the one real decision this adds:
whether the new model gets its own router or nests under the existing one.

**Module and model both exist** → audit that model against this checklist
before writing anything; only create what's missing, and don't rewrite
what's already there and correct:

| Piece | Path | Check |
|---|---|---|
| Model | `app/<domain>/models/<name>.py` | Extends `BaseModel`; `__tablename__` set |
| Repository | `app/<domain>/repository/<name>.py` | Extends `BaseRORepository[T]`/`BaseRWRepository[T]`; `model_class` set; has `get_<name>_repository`/`<Name>RepositoryDep` |
| Schemas | `app/<domain>/schemas/<name>.py` | `<Name>Create`, `<Name>Update`, `<Name>Response`, `<Name>ListParams(BaseListParams)` |
| Service | `app/<domain>/services/<name>.py` | Composes the repository; has `get_<name>_service`/`<Name>ServiceDep` |
| Routes | `app/<domain>/routes/<name>.py` | One `APIRouter` per model (or nested under a parent's — see below); `prefix`/`tags` on the router; list/get/create/update/delete endpoints |
| Wired into app | `app/main.py` | `app.include_router(<name>_router)` present |
| Migration-aware | `alembic/env.py` | Model imported so autogenerate sees it |
| Tests | `app/<domain>/tests/test_<name>_routes.py` | Covers list/get/create/update/delete, including a not-found case |
| `__init__.py` exports | `models/`, `repository/`, `schemas/`, `services/`, `routes/` `__init__.py` | This model's pieces are in `__all__` alongside any others already there |

If every row is present and correct, say so — don't add speculative
"just in case" code or a second implementation of something that exists.

## File layout produced

One file per model per layer — the layout already scales to multiple
models in one module without restructuring anything:

```
app/<domain>/
├── __init__.py
├── models/
│   ├── __init__.py           # exports every model in the module
│   ├── <name>.py
│   └── <name2>.py             # a second model, same module
├── repository/
│   ├── __init__.py
│   ├── <name>.py
│   └── <name2>.py
├── schemas/
│   ├── __init__.py
│   ├── <name>.py
│   └── <name2>.py
├── services/
│   ├── __init__.py
│   ├── <name>.py
│   └── <name2>.py
├── routes/
│   ├── __init__.py
│   ├── <name>.py
│   └── <name2>.py
└── tests/
    ├── __init__.py
    ├── test_<name>_routes.py
    └── test_<name2>_routes.py
```

Only add the subfolders the domain actually needs — a read-only/reporting
domain might skip `services/` and go routes → repository directly (see
AGENTS.md: "routes → services → repositories → models... they call a
service (or repository, for simple CRUD)"). This skill's default recipe
includes a service layer because it was explicitly asked for and because it
gives you a place to grow business logic without reshaping the routes later.

## Step 1: model (see `base-model` skill)

```python
# app/items/models/item.py
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.base.models import BaseModel


class Item(BaseModel):
    __tablename__ = "items"

    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(String, nullable=True)

    @classmethod
    def get_searchable_fields(cls) -> list[str]:
        return ["name"]
```

```python
# app/items/models/__init__.py
from app.items.models.item import Item

__all__ = ["Item"]
```

## Step 2: repository (see `base-repository` skill)

Co-locate the dependency wiring (`get_<name>_repository` / `<Name>RepositoryDep`)
with the repository class itself — same pattern as `SessionDep` living next
to `get_session` in `app/base/db/db.py`.

```python
# app/items/repository/item.py
from typing import Annotated

from fastapi import Depends

from app.base.db.db import SessionDep
from app.base.repositories.base import BaseRWRepository
from app.items.models import Item


class ItemRepository(BaseRWRepository[Item]):
    model_class = Item


def get_item_repository(session: SessionDep) -> ItemRepository:
    return ItemRepository(session)


ItemRepositoryDep = Annotated[ItemRepository, Depends(get_item_repository)]
```

```python
# app/items/repository/__init__.py
from app.items.repository.item import (
    ItemRepository,
    ItemRepositoryDep,
    get_item_repository,
)

__all__ = ["ItemRepository", "ItemRepositoryDep", "get_item_repository"]
```

Use `BaseRORepository[Item]` instead if the domain is genuinely read-only.

## Step 3: schemas

No `Field(..., ...)` Ellipsis (see the `fastapi` skill) — a bare annotation
or `Field(default=..., ...)`/`Field(max_length=...)` with no positional
`...` is all that's needed for required/optional fields.

```python
# app/items/schemas/item.py
from pydantic import BaseModel, ConfigDict, Field

from app.base.schemas.base_list_params import BaseListParams


class ItemCreate(BaseModel):
    name: str = Field(max_length=255)
    description: str | None = None


class ItemUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=255)
    description: str | None = None


class ItemResponse(BaseModel):
    id: int
    name: str
    description: str | None = None

    model_config = ConfigDict(from_attributes=True)


class ItemListParams(BaseListParams):
    def get_filters(self) -> list[tuple[str, str, object]]:
        return []
```

`ItemUpdate` fields are all optional (partial update / `PATCH` semantics) —
the service layer applies only the fields actually sent (see Step 4).
`ItemListParams.get_filters()` starts empty; override it to translate typed
fields into repository `filters` tuples once the domain needs filtering
beyond free-text search (see the `base-repository` skill's `FilterOperator`
table).

```python
# app/items/schemas/__init__.py
from app.items.schemas.item import ItemCreate, ItemListParams, ItemResponse, ItemUpdate

__all__ = ["ItemCreate", "ItemListParams", "ItemResponse", "ItemUpdate"]
```

## Step 4: service

The service composes the repository and owns "fetch-then-mutate" semantics
(e.g. `update`/`delete` call `get_by_id` first so a missing resource 404s
via `NotFoundException`, rather than the repository silently no-op'ing on
an unmatched filter).

```python
# app/items/services/item.py
from typing import Annotated

from fastapi import Depends

from app.items.models import Item
from app.items.repository.item import ItemRepository, ItemRepositoryDep
from app.items.schemas.item import ItemCreate, ItemListParams, ItemUpdate


class ItemService:
    def __init__(self, repository: ItemRepository):
        self.repository = repository

    async def list_items(self, params: ItemListParams) -> tuple[list[Item], int]:
        filters = params.get_filters()
        items = await self.repository.list_as_records(
            limit=params.limit,
            offset=params.offset,
            sort_by=params.sort_by,
            search=params.q,
            filters=filters,
        )
        total = await self.repository.count(search=params.q, filters=filters)
        return items, total

    async def get_item(self, item_id: int) -> Item:
        return await self.repository.get_by_id(item_id)

    async def create_item(self, data: ItemCreate) -> Item:
        return await self.repository.create(Item(**data.model_dump()))

    async def update_item(self, item_id: int, data: ItemUpdate) -> Item:
        item = await self.repository.get_by_id(item_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(item, field, value)
        return await self.repository.update(item)

    async def delete_item(self, item_id: int) -> None:
        await self.repository.get_by_id(item_id)  # raises NotFoundException if missing
        await self.repository.soft_delete_by_id(item_id)


def get_item_service(repository: ItemRepositoryDep) -> ItemService:
    return ItemService(repository)


ItemServiceDep = Annotated[ItemService, Depends(get_item_service)]
```

Note the class constructor takes a plain `ItemRepository` (not the
`Annotated`/`Dep` alias) — the `Dep` alias is only for parameters of
functions FastAPI calls as dependencies (`get_item_service` here). This is
the "wrap a class in a function dependency" pattern from the `fastapi` skill.

```python
# app/items/services/__init__.py
from app.items.services.item import ItemService, ItemServiceDep, get_item_service

__all__ = ["ItemService", "ItemServiceDep", "get_item_service"]
```

## Step 5: routes

`response_model=` is the right tool here (not a bare return-type
annotation) because the route returns the ORM `Item`/`list[Item]` the
service gives back, while the public schema is `ItemResponse` — exactly the
case the `fastapi` skill's "when to use `response_model`" section describes.
Route functions return `-> Any` and let FastAPI's `response_model`
validate/filter/serialize (via `ItemResponse`'s `from_attributes=True`).
`prefix`/`tags` go on the `APIRouter` itself, one HTTP method per function,
no `Field(...)` Ellipsis anywhere.

```python
# app/items/routes/item.py
from typing import Annotated, Any

from fastapi import APIRouter, Query, status

from app.base.schemas.base import PaginatedListResponse
from app.items.schemas.item import ItemCreate, ItemListParams, ItemResponse, ItemUpdate
from app.items.services.item import ItemServiceDep

item_router = APIRouter(prefix="/items", tags=["items"])


@item_router.get("", response_model=PaginatedListResponse[ItemResponse])
async def list_items(
    service: ItemServiceDep, params: Annotated[ItemListParams, Query()]
) -> Any:
    items, total = await service.list_items(params)
    return PaginatedListResponse(
        data=items, total_count=total, limit=params.limit, offset=params.offset
    )


@item_router.get("/{item_id}", response_model=ItemResponse)
async def get_item(item_id: int, service: ItemServiceDep) -> Any:
    return await service.get_item(item_id)


@item_router.post(
    "", status_code=status.HTTP_201_CREATED, response_model=ItemResponse
)
async def create_item(data: ItemCreate, service: ItemServiceDep) -> Any:
    return await service.create_item(data)


@item_router.patch("/{item_id}", response_model=ItemResponse)
async def update_item(item_id: int, data: ItemUpdate, service: ItemServiceDep) -> Any:
    return await service.update_item(item_id, data)


@item_router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_item(item_id: int, service: ItemServiceDep) -> None:
    await service.delete_item(item_id)
```

`delete_item` genuinely returns `None` (no `response_model` needed) since
`204 No Content` has no body. `DELETE` maps to `soft_delete_by_id` (via the
service) — a hard delete is available on the repository but isn't exposed
as a route by default; only add one if the domain explicitly needs
irreversible deletion.

```python
# app/items/routes/__init__.py
from app.items.routes.item import item_router

__all__ = ["item_router"]
```

## Step 6: wire it up

**`app/main.py`** — register the router inside `create_app()`:

```python
from app.items.routes import item_router
# ...
app.include_router(item_router)
```

**`alembic/env.py`** — import the model so autogenerate sees its table
(there's a comment block there showing exactly this line):

```python
from app.items.models import Item  # noqa: F401
```

Then: `make migrate-create name=add_items_table`, review the generated
migration, `make migrate`. See the `sqlalchemy` skill for the full
migration workflow.

## Step 7: tests

Tests live **inside the module** (`app/<domain>/tests/`), not in a parallel
top-level `tests/` tree — see `app/health/tests/test_health.py` for the
existing example. The repo-root `conftest.py` provides `anyio_backend` (and
`mock_async_session`, for repository-level tests) to every module
automatically via pytest's conftest inheritance; you don't need a
per-module conftest unless the module needs its own fixtures.

For route-level tests, override the service dependency (not the DB session)
so tests never need a real database — the override key is the plain
function (`get_item_service`), not the `Annotated` alias:

```python
# app/items/tests/test_item_routes.py
from unittest.mock import AsyncMock, Mock

import pytest
from httpx import ASGITransport, AsyncClient

from app.base.exceptions import NotFoundException
from app.items.models import Item
from app.items.services.item import ItemService, get_item_service
from app.main import create_app


@pytest.fixture
def mock_item_service():
    service = Mock(spec=ItemService)
    service.list_items = AsyncMock(return_value=([], 0))
    service.get_item = AsyncMock()
    service.create_item = AsyncMock()
    service.update_item = AsyncMock()
    service.delete_item = AsyncMock()
    return service


@pytest.fixture
async def item_client(mock_item_service):
    app = create_app()
    app.dependency_overrides[get_item_service] = lambda: mock_item_service
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.mark.anyio
async def test_create_item(item_client, mock_item_service):
    mock_item_service.create_item.return_value = Item(id=1, name="Widget", description=None)
    response = await item_client.post("/items", json={"name": "Widget"})
    assert response.status_code == 201
    assert response.json() == {"id": 1, "name": "Widget", "description": None}


@pytest.mark.anyio
async def test_get_item_not_found(item_client, mock_item_service):
    mock_item_service.get_item.side_effect = NotFoundException("Item with ID 1 not found")
    response = await item_client.get("/items/1")
    assert response.status_code == 404
    assert response.json()["type"] == "not_found_error"
```

Cover at minimum: list, get-by-id, create, update, delete, and one
not-found case (proving the global exception handler wiring works for this
domain too). Build a fresh `app = create_app()` per test module (as above)
rather than reusing a shared app instance — `dependency_overrides` set on a
shared app leak across tests otherwise.

## Multiple models in one module

Adding a second model to an existing module (e.g. `ItemCategory` alongside
`Item` in `app/items/`) repeats Steps 1–7 for the new model's own files —
`models/item_category.py`, `repository/item_category.py`,
`schemas/item_category.py`, `services/item_category.py`,
`routes/item_category.py`, `tests/test_item_category_routes.py` — and adds
each to the relevant `__init__.py`'s `__all__` alongside the first model's
exports. The one new decision is how the second model's router relates to
the first's:

**Independent resource** (has its own lifecycle, is listed/fetched on its
own) → its own top-level router, registered separately in `app/main.py`:

```python
# app/items/routes/item_category.py
item_category_router = APIRouter(prefix="/item-categories", tags=["items"])
```

**Owned sub-resource** (only ever exists in the context of a parent, e.g.
variants of an item) → nest the prefix under the parent, and thread the
parent's ID through the service/repository calls to scope every query to
it:

```python
# app/items/routes/item_variant.py
item_variant_router = APIRouter(
    prefix="/items/{item_id}/variants", tags=["items"]
)


@item_variant_router.get("", response_model=PaginatedListResponse[ItemVariantResponse])
async def list_item_variants(
    item_id: int, service: ItemVariantServiceDep,
    params: Annotated[ItemVariantListParams, Query()],
) -> Any:
    items, total = await service.list_for_item(item_id, params)
    return PaginatedListResponse(
        data=items, total_count=total, limit=params.limit, offset=params.offset
    )
```

Where `list_for_item` adds `("item_id", "eq", item_id)` to the filters
before delegating to `list_as_records` (see the `base-repository` skill).

If the two models have a real relationship (FK + `relationship()`, per the
`base-model` skill), that also unlocks dotted-relation filtering from
either side — e.g. `ItemRepository` can filter
`[("category.name", "eq", "Electronics")]` without any extra code, since
`BaseRepository` auto-joins one level of relationship.

Both models still share one `alembic/env.py` import block, one
`app/main.py` (two `include_router` calls), and one `app/<domain>/tests/`
directory (one test file per model's routes) — nothing about the module's
top-level wiring is duplicated per model.

## Things to avoid

- Don't reimplement filtering/pagination/soft-delete in the repository —
  `BaseRepository` already has it (see `base-repository` skill).
- Don't raise `HTTPException` from the service — raise
  `app/base/exceptions.py` exceptions (`NotFoundException`, etc.); the
  global handlers (see `base-module` skill) do the HTTP translation.
- Don't skip the service's "fetch first" step in `update_item`/`delete_item`
  — without it, updating/deleting a nonexistent ID silently no-ops instead
  of 404ing.
- Don't put `prefix`/`tags` on `app.include_router()` instead of the
  `APIRouter(...)` constructor.
- Don't create a top-level `tests/<domain>/` directory — tests go inside
  `app/<domain>/tests/`.
- Don't forget to import the new model in `alembic/env.py` — otherwise
  `--autogenerate` silently produces an empty migration.
- Don't create a second `app/<domain2>/` module for a model that's really
  part of an existing domain (e.g. don't make `app/item_categories/` for
  something that only ever exists attached to `Item`) — add it as a second
  model inside the existing module instead (see "Multiple models in one
  module").
- Don't merge two unrelated models' routes into one router file "since
  they're in the same module" — one router per model (nested under a
  parent's prefix if it's a genuine sub-resource), same as one
  model/repository/schema/service file per model.
