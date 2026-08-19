---
name: base-repository
description: How to use app/base/repositories/ (BaseRepository, BaseRORepository, BaseRWRepository, FilterOperator) to build a new domain repository — the full method-by-method API, filtering/search/sort/pagination, and soft-delete semantics. Use whenever writing a repository or calling filters/search/sort_by/limit/offset. For defining the model itself, see the base-model skill.
---

# Using `app/base/repositories/`

`app/base/repositories/base.py` and `filter_operator.py` are what every
domain repository in this codebase extends. This skill is the
method-by-method usage reference for that layer, and assumes the model
already exists (see the `base-model` skill) and you already have a session
(see the `sqlalchemy` skill) — it focuses purely on the repository API
surface.

## The two files

- **`app/base/repositories/base.py`** — `BaseRepository[T: BaseModel]` (the
  shared query/filter/search/sort/pagination logic), `BaseRORepository[T]`
  (read-only), `BaseRWRepository[T]` (adds create/update/delete/soft-delete).
  Every domain repository extends `BaseRORepository[T]` or
  `BaseRWRepository[T]`.
- **`app/base/repositories/filter_operator.py`** — the `FilterOperator` enum
  used by the `filters` argument everywhere below.

## Defining the repository

```python
# app/items/repository/item.py
from app.base.repositories.base import BaseRWRepository
from app.items.models import Item


class ItemRepository(BaseRWRepository[Item]):
    model_class = Item
```

Choose `BaseRORepository[Item]` instead if the domain never creates/updates/
deletes through this repository (e.g. a read-only reporting view).
`model_class` is required — it's what every query below is built against.

## What you get for free

### Reading

```python
items = await repo.list_as_records(
    limit=20, offset=0, sort_by="-created_at", search="acme",
    filters=[("company_id", "eq", 1), ("archived_at", "is_null", None)],
)
total = await repo.count(search="acme", filters=[("company_id", "eq", 1)])
item = await repo.get_by_id(42)   # raises NotFoundException if missing
```

- `list_as_records(limit, offset, sort_by, search, filters)` → `list[T]`.
- `count(search, filters)` → `int`. Pass the *same* `search`/`filters` you
  passed to `list_as_records` to get a matching total for pagination.
- `get_by_id(id)` → `T`, or raises `NotFoundException` — never returns
  `None`. Don't add a `get_by_id_or_none`; check via `try`/`except
  NotFoundException` if a call site genuinely needs "not found" to be
  non-exceptional.
- Archived (soft-deleted) rows are **excluded by default** from all of the
  above. To include them, build off `get_base_query(include_archived=True)`
  yourself (see "Writing a custom query method" below) rather than trying to
  pass it through `list_as_records`/`count`, which don't expose that flag.

### Writing (`BaseRWRepository` only)

```python
item = await repo.create(Item(name="Widget", company_id=1))
items = await repo.bulk_insert([Item(name="A"), Item(name="B")])
item.name = "Updated"
item = await repo.update(item)

await repo.delete_by_id(42)                       # hard delete
await repo.delete([("company_id", "eq", 1)])       # hard delete by filter

rowcount = await repo.soft_delete_by_id(42)         # sets archived_at
rowcount = await repo.soft_delete([("company_id", "eq", 1)])
rowcount = await repo.restore_by_id(42)             # clears archived_at
rowcount = await repo.restore([("company_id", "eq", 1)])
```

- `create`/`update`/`bulk_insert` call `flush()` + `refresh()`, not
  `commit()` — the transaction is still open when they return (see the
  `sqlalchemy` skill for why).
- `create`/`update`/`bulk_insert` translate a unique-constraint
  `IntegrityError` into `AlreadyExistsException`; any other DB error becomes
  `DatabaseException`. Catch those from `app/base/exceptions.py`, not
  `SQLAlchemyError`.
- `delete`/`delete_by_id` are **hard** deletes (the row is gone). Prefer
  `soft_delete`/`soft_delete_by_id` for anything user-facing so it can be
  restored and stays out of `archived_at`-filtered queries automatically.
- `soft_delete`/`restore` return the affected row count (`int`), not the
  row(s) — re-fetch via `get_by_id` afterward if you need the updated model.

## Filtering (`FilterOperator`)

`filters` is always `list[tuple[field_name, operator, value]]`, ANDed
together. `field_name` can be a column on the model, or one level of
relationship via dot notation (`"company.name"` — auto-joins `company` if
not already joined; nested dots like `"company.owner.name"` raise
`ValidationException`, only one level is supported).

| Operator | Meaning | Example |
|---|---|---|
| `eq` / `ne` | `=` / `!=` | `("status", "eq", "active")` |
| `lt` / `lte` / `gt` / `gte` | `<` `<=` `>` `>=` | `("price", "gte", 10)` |
| `in` / `not_in` | `IN` / `NOT IN` | `("status", "in", ["a", "b"])` |
| `like` / `not_like` | case-insensitive `LIKE` | `("name", "like", "%foo%")` |
| `is_null` / `is_not_null` | `IS NULL` / `IS NOT NULL` (value ignored) | `("archived_at", "is_null", None)` |

An unknown operator string or an invalid field name both raise
`ValidationException` — this is how `BaseListParams.get_filters()`
overrides (see the `pydantic-settings`/schema conventions in `AGENTS.md`)
should fail: let the `ValidationException` propagate, don't pre-validate
yourself.

## Search and sort

- `search="acme"` does a case-insensitive `LIKE '%acme%'` **OR**-ed across
  every field in `model_class.get_searchable_fields()`. If that list is
  empty (the default), `search` is silently a no-op — implement it on the
  model if you need search to work.
- `sort_by="-created_at"` or `sort_by="name,-created_at"` (comma-separated,
  `-` prefix = descending). Fields must exist directly on `model_class`
  (not through a relationship — sorting doesn't auto-join like filtering
  does).

## Writing a custom query method

Don't reimplement filter/search/sort/pagination in a domain repository —
compose the protected helpers `BaseRepository` already exposes:

```python
class ItemRepository(BaseRWRepository[Item]):
    model_class = Item

    async def get_by_company(self, company_id: int) -> list[Item]:
        query = self.get_base_query().where(Item.company_id == company_id)
        result = await self.session.execute(query)
        return list(result.scalars().all())
```

Only reach for `get_list_query()`/`get_count_query()` directly (instead of
`list_as_records`/`count`) when you need to further modify the `Select`
before executing it — e.g. adding an `options(selectinload(...))` for eager
loading, which none of the base methods do by default.

## Things to avoid

- Don't hand-roll pagination/filtering SQL — every one of the operators
  above and `limit`/`offset`/`sort_by`/`search` is already implemented on
  `BaseRepository`.
- Don't call `get_by_id` and treat a `None` return as "not found" — it never
  returns `None`, it raises. Don't wrap every call in a redundant
  `try/except NotFoundException` either; let it propagate to
  `app/base/exception_handlers.py` unless the call site has a real reason to
  handle "not found" differently.
- Don't use `delete()`/`delete_by_id()` for anything a user can trigger
  unless hard-delete is actually the intended behavior — use `soft_delete*`.
- Don't bypass `model_class` and query a model directly with `select(Item)`
  from inside a route/service — go through the repository so filtering,
  archived-row exclusion, and exception translation stay consistent.
