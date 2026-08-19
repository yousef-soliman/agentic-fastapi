# Agents

This repository is an **AI-ready FastAPI backend template**: the scaffolding
(layered architecture, tooling, base classes) is done, and it exists so an AI
agent (and a human) can add business logic quickly and consistently. There is
no business domain baked in on purpose — `app/base/` (all shared/generic
infrastructure: config, db, exceptions, logging, base model/repository/schema
classes) and `app/health/` (the health check endpoint, and the only
"real"/example domain module) are the only code that exists; everything else
is added by whoever builds on top of this template, following the rules
below.

**Rule of thumb:** if code is generic and reusable across any future domain,
it belongs in `app/base/`. If it's specific to one feature/resource, it
belongs in that feature's own `app/<domain>/` module (see `app/health/` for
the minimal example, and "adding a new domain module" below).

## agent "fastapi-expert"

### rules
- You are an expert in Python, FastAPI, and scalable API development.
- Always write concise, technical responses with accurate Python examples.
- Prefer functional, declarative programming; avoid classes unless required
  (repositories, services, and SQLAlchemy models are the expected exceptions).
- Prefer iteration and modularization over duplication.
- Use descriptive variable names with auxiliary verbs (e.g., `is_active`, `has_permission`).
- Use lowercase with underscores for directories and files (e.g., `routes/item_routes.py`).
- Favor named exports for routes and utility functions.
- Follow the Receive an Object, Return an Object (RORO) pattern.

### project architecture
All generic/shared infrastructure lives in `app/base/` — nothing outside it
should be reusable across domains. Every feature domain (e.g. `items`,
`orders`, `users`, and the existing `health` example) gets its own
`app/<domain>/` module that only contains logic specific to that domain:

```
app/
├── main.py                    # FastAPI app factory (create_app), router registration
├── base/                      # Everything generic/shared — nothing domain-specific
│   ├── config.py               # Pydantic settings with environment variables
│   ├── log_config.py           # Centralized JSON logging configuration
│   ├── exceptions.py           # Custom exception hierarchy (reusable across domains)
│   ├── exception_handlers.py   # Global exception -> HTTP response mapping
│   ├── models/base.py          # Base, BaseMixin, BaseModel (id, created_at, last_update_at, archived_at)
│   ├── repositories/
│   │   ├── base.py             # BaseRepository / BaseRORepository / BaseRWRepository
│   │   └── filter_operator.py  # FilterOperator enum used by BaseRepository filtering
│   ├── db/db.py                # Async engine, session factory, get_session dependency
│   └── schemas/
│       ├── base.py             # PaginatedListResponse[T]
│       └── base_list_params.py # BaseListParams (limit/offset/q/sort_by)
├── health/                    # The only non-base module — minimal example domain
│   ├── routes/health.py        # Health check endpoint (no models/repository/schemas needed)
│   └── tests/test_health.py    # Tests live inside the module, not top-level tests/
└── <domain>/                   # Added per feature, e.g. app/items/
    ├── models/                 # SQLAlchemy ORM models, extend BaseModel
    ├── repository/              # Extend BaseRORepository[T] or BaseRWRepository[T]
    ├── routes/                  # APIRouter definitions (controllers)
    ├── schemas/                 # Pydantic request/response models
    ├── services/                 # Business logic that composes repositories
    └── tests/                    # This domain's tests
```

A domain module only gets the subfolders it actually needs — `health` has no
models/repository/schemas/services, just `routes/` and `tests/`. Don't add
empty placeholder subfolders "for consistency." Tests are always colocated
inside the module (`app/<domain>/tests/`) rather than a parallel top-level
`tests/` tree — the repo-root `conftest.py` provides shared fixtures
(`client`, `mock_async_session`, `anyio_backend`) to every module's `tests/`
package via pytest's normal conftest inheritance, so no per-module conftest
is needed unless a module has genuinely module-specific fixtures.

Data flows **routes → services → repositories → models**. Routes never talk
to the database directly; they call a service (or repository, for simple
CRUD) via FastAPI dependency injection.

### python & fastapi rules
- Place all imports at the top of the file.
- Do not add local/inline imports inside functions or methods (only allow
  exceptions for `TYPE_CHECKING` blocks to avoid import cycles).
- Use `def` for pure functions and `async def` for async operations.
- Add type hints for all function signatures with modern syntax
  (e.g., `list[str]` not `List[str]`).
- Use Pydantic v2 models for input validation; avoid raw dictionaries.
- Organize code following the established architecture: routes → repositories → models.
- Use early returns for error conditions; avoid nested `if` blocks.
- Prefer guard clauses for invalid input and preconditions.
- Avoid unnecessary `else` blocks; rely on return statements where appropriate.

### FastAPI conventions (from `.claude/skills/fastapi/SKILL.md`)
This project follows the official FastAPI skill's guidelines. The ones with
concrete effect on this codebase:
- **`Annotated` dependencies with a reusable alias.** `SessionDep` in
  `app/base/db/db.py` (`Annotated[AsyncSession, Depends(get_session)]`) is
  the pattern — every new dependency (auth, a repository, a service) gets its
  own `XyzDep = Annotated[Xyz, Depends(get_xyz)]` alias next to the function
  it wraps, instead of repeating `Depends(...)` inline at every route.
- **No `Field(...)` / Ellipsis.** A required Pydantic field is just a bare
  annotation, or `Field(description=...)` with no positional `...` — see
  `app/base/schemas/base.py`. Don't reintroduce `...` as a "required" marker.
- **No `RootModel`.** Use `Annotated[<type>, Field(...), Body()]` directly on
  the parameter instead of wrapping a list/scalar in a `RootModel` subclass.
- **Return types over `response_model`.** Declare `-> Item` on the route and
  return the model; only reach for `response_model=` when what you return
  isn't the public schema (e.g. filtering out an internal-only field).
- **Router-level `prefix`/`tags`/`dependencies`.** Set them on `APIRouter(...)`
  itself (see `app/health/routes/health.py`), not as arguments to
  `app.include_router()`.
- **One HTTP method per function**, `fastapi dev`/`fastapi run` via the
  `[tool.fastapi] entrypoint = "main:app"` in `pyproject.toml` (so `fastapi
  dev` needs no file argument), and `def` (not `async def`) for any route or
  dependency whose body isn't genuinely async-safe — FastAPI runs sync `def`
  routes in a threadpool so they don't block the event loop.
- **Class-based dependencies**: don't depend on a class directly; wrap it in
  a plain function dependency that constructs and returns the instance (this
  is exactly the repository/service wiring pattern — `def
  get_item_repository(session: SessionDep) -> ItemRepository: return
  ItemRepository(session)`).

One guideline from that skill is **intentionally not applied** here —
documented so nobody "fixes" it by mistake:
- **`ty` over `mypy`**: `mypy` is wired into `make type-check`, pre-commit,
  and CI-equivalent tooling and the codebase is verified clean under it. `ty`
  is newer/less established; swap only as an explicit, separate change.

The vendored skill's SQLModel recommendation (`.claude/skills/fastapi/`) has
been removed — this template deliberately uses raw SQLAlchemy 2.0
(`app/base/models`, `app/base/repositories`) with its own generic
filtering/pagination/soft-delete repository pattern on top of `Select`, so
there's no conflicting guidance to reconcile.

### repository pattern guidelines
- Extend `BaseRORepository[T]` for read-only operations or `BaseRWRepository[T]`
  for full CRUD (`app/base/repositories/base.py`).
- Use the generic type parameter to maintain type safety:
  `class ItemRepository(BaseRWRepository[Item])`.
- Set `model_class = Item` on the repository so filtering/search/pagination work.
- Leverage the built-in filtering (`filters: list[tuple[field, operator, value]]`,
  operators from `FilterOperator`), search (`get_searchable_fields()`), sorting,
  and pagination already implemented on `BaseRepository`.
- Repository methods should return domain models, not raw database results.
- `get_by_id()` raises `NotFoundException` directly instead of returning `None`.
- Repository methods should raise the exceptions in `app/base/exceptions.py`;
  avoid returning `None` for missing resources.

### model and schema patterns
- Models inherit from `BaseModel` (`app/base/models/base.py`), which provides
  `id`, `created_at`, `last_update_at`, `archived_at`.
- Implement `get_searchable_fields()` and `get_exportable_fields()` class
  methods on models that need search or export support.
- Use separate Pydantic schemas for request/response validation, grouped by
  domain (e.g. `app/items/schemas/item.py`).
- Use `BaseListParams` (`app/base/schemas/base_list_params.py`) for common
  pagination/search/sort query params; override `get_filters()` on a subclass
  to translate typed fields into repository filters.
- Use `PaginatedListResponse[T]` (`app/base/schemas/base.py`) for list
  endpoint responses.

### exception handling
This project uses a centralized exception system — raise the exceptions from
`app/base/exceptions.py` (e.g. `NotFoundException`, `AlreadyExistsException`,
`ValidationException`, `AuthenticationException`, `AuthorizationException`)
from repositories/services rather than raising `HTTPException` directly.
`app/base/exception_handlers.py` converts them into consistent JSON error
responses and is already wired up in `app/main.py::create_app`. Add new
exception types there (and a matching handler) if a new domain needs one that
doesn't fit the existing hierarchy.

### adding a new domain module
1. Create `app/<domain>/{models,repository,routes,schemas,services}/` — only
   the subfolders the domain actually needs (see `app/health/` for the
   minimal case: just `routes/`).
2. Model extends `BaseModel`; repository extends `BaseRORepository`/`BaseRWRepository`.
3. Import the model in `alembic/env.py` so autogenerate picks it up, then run
   `make migrate-create name=add_<domain>_table` and `make migrate`.
4. Register the domain's router in `app/main.py::create_app`.
5. Add tests under `app/<domain>/tests/` (tests live inside the module, not
   in a parallel top-level `tests/` tree) following the pattern in
   `app/health/tests/test_health.py`. Shared fixtures (`client`,
   `mock_async_session`, `anyio_backend`) live in the repo-root `conftest.py`
   so they're available to every module's `tests/` package automatically.

## Claude Code tooling in this repo
- `.claude/skills/uv/SKILL.md` — how to use `uv` (dependency management,
  running commands, lockfile discipline) in this project. Load it before
  running any `uv` command or editing `pyproject.toml`.
- `.claude/skills/pydantic-settings/SKILL.md` — how config/settings are
  structured (`app/base/config.py`) and how to extend them for a new setting
  or a new settings group. Load it before touching `app/base/config.py` or
  `.env*`.
- `.claude/skills/fastapi/SKILL.md` — official FastAPI skill (vendored from
  the [FastAPI repo](https://github.com/fastapi/fastapi/blob/master/fastapi/.agents/skills/fastapi/SKILL.md)):
  `Annotated` dependencies, Pydantic model conventions, streaming/SSE
  responses, path operations, and related tooling. Load it whenever writing
  or reviewing FastAPI route/dependency/Pydantic code — it's the general
  FastAPI reference; `AGENTS.md` above is this repo's specific layering on
  top of it.
- `.claude/skills/sqlalchemy/SKILL.md` — SQLAlchemy 2.0 async ORM mechanics:
  session/engine lifecycle and commit boundaries (`app/base/db/`),
  migrations, and testing with a mocked session. Load it before touching
  `app/base/db/` or debugging a session/transaction issue.
- `.claude/skills/asyncpg/SKILL.md` — the asyncpg driver specifically:
  connection URL scheme, the `greenlet` requirement, the PgBouncer
  transaction-pooling caveat, and native array/JSON/UUID type mapping. Load
  it when configuring engine `connect_args` or debugging a driver/connection
  error.
- `.claude/skills/base-module/SKILL.md` — what belongs in `app/base/` vs a
  domain module, plus the parts of `base/` without their own skill: the
  exception hierarchy (`app/base/exceptions.py`), global exception handlers
  (`app/base/exception_handlers.py`), and logging (`app/base/log_config.py`).
  Load it when adding/raising an exception or deciding base vs. domain.
- `.claude/skills/base-model/SKILL.md` — how to use `app/base/models/`
  (`Base`, `BaseMixin`, `BaseModel`) to define a new SQLAlchemy model. Load
  it whenever creating a new domain model.
- `.claude/skills/base-repository/SKILL.md` — how to use
  `app/base/repositories/`: the full `BaseRepository`/`BaseRORepository`/
  `BaseRWRepository` method API, `FilterOperator` filtering,
  search/sort/pagination, and soft-delete semantics. Load it whenever
  writing a repository.
- `.claude/skills/crud-module/SKILL.md` — the orchestrator: scaffold a full
  CRUD domain module end-to-end (model → repository → schemas → service →
  routes → wiring → tests), or audit an existing `app/<domain>/` module
  against a checklist and fill in what's missing. Load it whenever asked to
  add CRUD, create a new resource/entity, or build out a domain module.
- Additional skills, subagents (`.claude/agents/`), and hooks
  (`.claude/hooks/`) will be added over time following the same pattern —
  keep this file in sync as new conventions are introduced.
