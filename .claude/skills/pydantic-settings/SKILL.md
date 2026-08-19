---
name: pydantic-settings
description: How environment/config settings are structured and extended in this project using pydantic-settings. Use whenever adding a new setting, a new settings group (e.g. for a new external service), reading .env, or touching app/base/config.py.
---

# pydantic-settings in this project

All runtime configuration comes from environment variables (loaded from
`.env` in development) via `pydantic_settings.BaseSettings`, defined in
`app/base/config.py`. Never read `os.environ` directly anywhere else in the
codebase — add or extend a settings class instead, and import the shared
`settings` singleton.

## Current structure

```python
# app/base/config.py
class DatabaseSettings(BaseSettings):
    host: str = "localhost"
    port: int = 5432
    ...
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", env_prefix="DB_",
    )

class Settings(BaseSettings):
    debug: bool = False
    db: DatabaseSettings = DatabaseSettings()
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore",
    )

settings = Settings()
```

- `Settings` is the single entry point. Import it as `from app.base.config import settings`.
- Grouped config (database, an external API, S3/object storage, auth secrets,
  ...) gets its own nested `BaseSettings` subclass with an `env_prefix`, and
  is attached to `Settings` as a field with a default instance — mirrors how
  `db: DatabaseSettings` works.
- `settings` is instantiated once at import time and reused everywhere
  (no per-request re-parsing, no DI needed to access it).

## Adding a single new setting

Add a field with a type hint and a sensible default directly to `Settings`
(or the relevant nested group):

```python
class Settings(BaseSettings):
    debug: bool = False
    request_timeout_seconds: int = 30   # new
```

Then set it via the environment or `.env`: `REQUEST_TIMEOUT_SECONDS=60`.
Field names map to env vars by uppercasing the field name (optionally
prefixed by `env_prefix`) — no manual wiring required.

## Adding a new settings group (new external service, new domain)

Follow the `DatabaseSettings` pattern exactly:

```python
class S3Settings(BaseSettings):
    bucket_name: str = ""
    signed_url_expiration: int = 3600

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        env_prefix="S3_",
    )


class Settings(BaseSettings):
    ...
    s3: S3Settings = S3Settings()
```

- Give every group its own `env_prefix` (`S3_`, `DB_`, ...) so variable names
  stay disambiguated and grep-able in `.env`.
- Every nested settings class repeats its own `env_file`/`extra="ignore"` —
  pydantic-settings does not inherit `model_config` from the parent, each
  `BaseSettings` subclass reads `.env` independently.
- Update `.env.example` with the new prefixed variables (placeholder values
  only, never real secrets) whenever a new group is added.
- If a value is only ever derived from other settings (like
  `Settings.database_url` from `DatabaseSettings.url`), expose it as a
  `@property`, not a stored field — keeps a single source of truth.

## Env file behavior

- `.env` is read once at process start (import time), not per-request.
  Changing `.env` requires a restart (or process reload in `fastapi dev`,
  which does pick it up automatically via its watcher).
- `.env` is gitignored; `.env.example` is committed with non-secret
  placeholders so a new clone can `cp .env.example .env` and run.
- `extra="ignore"` is set everywhere so unrelated env vars in `.env` (e.g.
  ones used by `docker-compose.yml` or CI) don't raise validation errors.
- Actual process environment variables always take precedence over `.env`
  file values — this is how production/CI overrides work without editing files.

## Validation and types

- Prefer precise types (`int`, `bool`, `SecretStr` for secrets, `HttpUrl` for
  URLs) over `str` — pydantic-settings coerces and validates env var strings
  into these automatically (`"true"`/`"1"` → `bool`, etc.).
- Use `SecretStr` for credentials/API keys so they don't leak into logs or
  `repr()`; call `.get_secret_value()` only at the point of use.
- If a setting is required with no sensible default (e.g. a production
  secret key), omit the default entirely — pydantic will raise at import
  time if it's missing, which is the desired fail-fast behavior. Don't give
  security-sensitive settings a hardcoded default value.

## Testing

- Don't monkeypatch `os.environ` in tests. Either construct a settings
  instance directly with overrides (`Settings(debug=True)`) and pass it in,
  or use `pytest`'s `monkeypatch.setenv(...)` before importing/reloading
  `app.base.config` if a test genuinely needs env-var-level overriding.
- Routes/services should receive `settings` (or the specific sub-group) via
  FastAPI dependency injection when it needs to be overridable in tests,
  rather than importing the module-level singleton deep inside business
  logic — makes it straightforward to substitute a test `Settings` instance.

## Things to avoid

- Don't read `os.environ`/`os.getenv` outside `app/base/config.py` — it bypasses
  validation, defaults, and `.env` loading, and makes the setting invisible
  to anyone grepping `app/base/config.py`.
- Don't put secrets (API keys, passwords) as literal defaults in code — set
  a safe non-production default only for genuinely non-secret settings
  (ports, feature flags, timeouts); leave secrets with no default so a
  missing one fails loudly instead of silently running with a real-looking
  placeholder.
- Don't create a second `Settings`/`BaseSettings` instance somewhere else in
  the codebase — there is exactly one `settings` singleton in `app/base/config.py`.
