---
name: base-model
description: How to use app/base/models/ (Base, BaseMixin, BaseModel) to define a new SQLAlchemy model in this project. Use whenever creating a new domain model or adding/changing a model's columns.
---

# Using `app/base/models/`

`app/base/models/base.py` defines three classes every domain model builds
on. This skill is specifically about defining the model; for the
repository that queries it, see the `base-repository` skill, and for
session/engine mechanics, see the `sqlalchemy` skill.

## The three classes

```python
class Base(DeclarativeBase):
    @classmethod
    def get_searchable_fields(cls) -> list[str]:
        return []

    @classmethod
    def get_exportable_fields(cls) -> list[str]:
        return []


class BaseMixin(Base):
    __abstract__ = True
    created_at: Mapped[datetime]
    last_update_at: Mapped[datetime | None]
    archived_at: Mapped[datetime | None]


class BaseModel(BaseMixin):
    __abstract__ = True
    id: Mapped[int]
```

- `Base` is the `DeclarativeBase` every model ultimately inherits, plus two
  class-method hooks (see below).
- `BaseMixin` adds the audit columns: `created_at` (set on insert),
  `last_update_at` (set on `onupdate`), `archived_at` (nullable — the
  soft-delete marker, see the `base-repository` skill).
- `BaseModel` = `BaseMixin` + an autoincrementing integer `id` primary key.
  **Every domain model extends `BaseModel`**, not `Base`/`BaseMixin`
  directly, unless you have a specific reason not to want an `id`,
  `created_at`, etc. (rare — e.g. a pure association table).

## Defining a model

```python
# app/items/models/item.py
from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.base.models import BaseModel


class Item(BaseModel):
    __tablename__ = "items"

    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(String, nullable=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)

    company: Mapped["Company"] = relationship(back_populates="items")

    @classmethod
    def get_searchable_fields(cls) -> list[str]:
        return ["name"]
```

- Always use the **typed 2.0 declarative style** — `Mapped[...]` +
  `mapped_column(...)` — never the legacy `Column(...)` style or a separate
  `declarative_base()` call. Every model shares the one `Base` from
  `app/base/models/base.py`.
- `__tablename__` is required (not inferred).
- Don't redeclare `id`, `created_at`, `last_update_at`, or `archived_at` —
  `BaseModel` already provides them.
- Index foreign keys you'll filter or join on frequently (`index=True`) —
  `BaseRepository`'s dotted-relation filters (`"company.name"`) join through
  these, and unindexed FK columns make that slow at scale.
- Use `relationship(...)` for anything you'll need to dot-filter through
  (`base-repository` skill) or eager-load — but only declare relationships
  you'll actually query; a model doesn't need a `relationship()` for every
  FK it has.

## `get_searchable_fields()` / `get_exportable_fields()`

Both are optional class methods defined on `Base` with an empty-list
default:

- **`get_searchable_fields()`** — column names the repository's free-text
  `search=` parameter will case-insensitive `LIKE`-match against (see the
  `base-repository` skill). Leave it unimplemented (empty list) if the
  model doesn't need search — it's just a silent no-op, not an error.
- **`get_exportable_fields()`** — a hook for a future dataframe/CSV export
  feature. **Nothing in `BaseRepository` currently reads this** — only
  implement it if you're building that export feature yourself; don't
  implement it "for completeness" on every model.

## Audit columns and soft delete

- `created_at` is set via a Python-side `default=` (not a DB-side
  `server_default`) — it's populated by SQLAlchemy at insert time, in UTC,
  with `tzinfo` stripped (naive UTC datetimes throughout — don't mix in
  timezone-aware values for these columns).
- `last_update_at` is populated the same way via `onupdate=` — it stays
  `None` until the first update.
- `archived_at` is the soft-delete marker: `None` = active, a timestamp =
  soft-deleted. `BaseRepository` excludes rows where `archived_at IS NOT
  NULL` from every query by default (see the `base-repository` skill) — you
  don't need to add your own `WHERE archived_at IS NULL` anywhere.

## Things to avoid

- Don't add `created_by`, tenant/organization IDs, or any other
  domain-specific audit column to `BaseMixin`/`BaseModel` — those go on the
  domain model itself (or a domain-specific mixin in that domain's
  `models/` package), so the shared base layer stays domain-agnostic (see
  the `base-module` skill's "rule of thumb").
- Don't use legacy SQLAlchemy 1.x style (`Column`, `declarative_base()`) —
  this codebase is 2.0-typed-style throughout, and mixing styles breaks the
  type-checking `BaseRepository[T: BaseModel]` relies on.
- Don't manually manage `created_at`/`last_update_at`/`archived_at` in
  application code (setting them directly in a route/service) — let the
  column defaults and `BaseRWRepository`'s `soft_delete`/`restore` methods
  own them.
- Don't implement `get_exportable_fields()` speculatively — it's currently
  unused; only add it alongside the export feature that reads it.
