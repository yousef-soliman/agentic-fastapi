---
name: base-module
description: What app/base/ is for and what belongs in it vs. a domain module, plus the parts of it that don't have their own skill — the exception hierarchy (app/base/exceptions.py), global exception handlers (app/base/exception_handlers.py), and JSON logging config (app/base/log_config.py). Use when deciding whether new code belongs in base/ vs a domain module, raising or adding an exception, or touching logging.
---

# `app/base/` — the shared/generic layer

`app/base/` is where every piece of code reusable across *any* future domain
lives. Nothing domain-specific belongs here — see AGENTS.md's "rule of
thumb": if it's generic and reusable, it's in `base/`; if it's specific to
one feature/resource, it's in that feature's own `app/<domain>/` module.

## Map of `app/base/`

| Path | What | Skill |
|---|---|---|
| `config.py` | Pydantic settings (env vars, `.env`) | `pydantic-settings` |
| `db/` | Async engine, session factory, `SessionDep` | `sqlalchemy` (+ `asyncpg` for driver specifics) |
| `models/` | `Base`, `BaseMixin`, `BaseModel` | `base-model` |
| `repositories/` | `BaseRepository`/`BaseRORepository`/`BaseRWRepository`, `FilterOperator` | `base-repository` |
| `schemas/` | `PaginatedListResponse`, `BaseListParams` | — (see AGENTS.md's "model and schema patterns") |
| `exceptions.py` | Custom exception hierarchy | **this skill** |
| `exception_handlers.py` | Exception → JSON HTTP response mapping | **this skill** |
| `log_config.py` | Structured JSON logging setup | **this skill** |

## Exceptions (`app/base/exceptions.py`)

Every exception extends `BaseAppException(message: str | None = None)`,
which has a class-level default `message` you can override per-instance.
Raise these from repositories/services instead of `HTTPException` — they get
converted into consistent JSON responses by `exception_handlers.py`, and
raising an app-level exception keeps your repository/service layer decoupled
from HTTP concerns entirely.

Existing exceptions and what maps to what HTTP status (via the handlers):

| Exception | HTTP status | Use for |
|---|---|---|
| `NotFoundException` | 404 | `get_by_id`-style lookups (already raised by `BaseRepository`) |
| `AlreadyExistsException` | 409 | Unique-constraint conflicts (already raised by `BaseRWRepository.create`/`update`) |
| `ValidationException` | 422 | Bad input the repository/service layer catches (already raised by `BaseRepository` filtering) |
| `AuthenticationException` | 401 | Auth failures |
| `AuthorizationException` | 403 | Permission failures |
| `DatabaseException` | 500 | Unexpected DB errors (already raised by `BaseRWRepository`) |
| `ServiceException` | 500 | Business-logic-layer failures |
| `FileProcessingException` | 400 | File upload/parsing failures |
| `ImportException` | 400 | Data import failures |
| `ExportException` | 500 | Data export failures |
| `ConfigurationException` | 500 | Invalid/missing configuration |
| `ExternalServiceException` | 500 | A downstream service call failed |
| `BusinessLogicException` | — (no handler yet) | Domain rule violations — add a handler before using this one, see below |

### Adding a new exception type

Only add one if none of the above genuinely fits — most CRUD/validation
cases are already covered. If you do add one:

1. Add the class to `app/base/exceptions.py`, extending `BaseAppException`.
2. Add a matching handler function + `app.add_exception_handler(...)` call
   in `app/base/exception_handlers.py::register_exception_handlers` —
   **order matters**: register it before the `BaseAppException` catch-all,
   or it'll never be reached (the catch-all handles it generically instead).
3. `add_exception_handler` calls need a `# type: ignore[arg-type]` comment
   (see the existing calls) — this is a known mypy/FastAPI stub variance
   issue for handlers typed against a specific exception subclass, not a
   real bug; don't try to "fix" it by widening the handler's parameter type
   to `Exception`.

`BusinessLogicException` currently has **no registered handler** — it falls
through to `base_app_exception_handler` (400, generic "Application Error").
Give it its own handler (with whatever status code fits, e.g. 400 or 422)
before relying on it in new code, or use `ValidationException` instead if
400/422-with-a-message is good enough.

## Exception handlers (`app/base/exception_handlers.py`)

`register_exception_handlers(app)` is called once in
`app/main.py::create_app`. Every handler follows the same shape: log at
`warning` (4xx, expected/client-caused) or `error` (5xx,
unexpected/server-caused), then return a `JSONResponse` with
`{"error": ..., "detail": exc.message, "type": "..._error"}`. Match that
shape for any new handler — response consumers (frontends, other services)
rely on `type` being a stable machine-readable string.

Don't add per-route `try`/`except` blocks that catch these exceptions and
build your own `JSONResponse` — that duplicates what the global handler
already does and produces inconsistent error bodies. Let the exception
propagate.

## Logging (`app/base/log_config.py`)

`setup_logging()` installs JSON-structured logging (via
`python-json-logger`) and is called once at import time in `app/main.py`,
**only when `settings.debug` is `False`** — in debug mode, logging is left
at Python's default (human-readable) config, since JSON logs are for
production log aggregation, not local development reading.

- Get a logger the standard way: `logger = logging.getLogger(__name__)` at
  module level — don't call `setup_logging()` again or configure logging
  per-module.
- Don't use `print()` for anything that should show up in production logs.
- `root` level is `DEBUG` if `settings.debug` else `INFO`; `uvicorn.access`/
  `fastapi_cli` are `INFO`, `uvicorn.error` is `WARNING` — adjust
  `LOGGING_CONFIG` in `log_config.py` directly if a new logger needs
  different treatment, rather than calling `logging.getLogger(...).setLevel(...)`
  ad hoc elsewhere.

## Things to avoid

- Don't put domain-specific code (a feature's models, routes, business
  rules) in `app/base/` — it belongs in that feature's `app/<domain>/`
  module. `base/` only grows when something is genuinely reusable by *any*
  future domain.
- Don't raise `HTTPException` directly from a repository or service — raise
  the appropriate `app/base/exceptions.py` exception and let
  `exception_handlers.py` do the HTTP translation.
- Don't add a new exception type without also registering its handler (see
  above) — an unhandled custom exception either 500s ungracefully or falls
  through to the generic `BaseAppException` handler with the wrong status
  code.
