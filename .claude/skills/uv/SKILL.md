---
name: uv
description: How to manage Python dependencies, run commands, and work with the virtual environment in this project using uv. Use whenever installing/adding/removing a package, running Python/pytest/ruff/mypy/alembic/uvicorn, editing pyproject.toml, or touching uv.lock.
---

# uv in this project

This project's dependencies, virtual environment, and Python version are all
managed by [uv](https://docs.astral.sh/uv/) — never `pip install` directly,
never hand-edit `uv.lock`, and never activate the venv manually. `uv.lock` is
committed to version control; it must stay in sync with `pyproject.toml`.

## Core rule: always run through `uv run`

Every Python command in this repo goes through `uv run`, which transparently
syncs the environment to match the lockfile before executing. Do not run
`python`, `pytest`, `ruff`, `mypy`, `alembic`, `uvicorn`, or `fastapi`
directly — always prefix with `uv run`.

```bash
uv run pytest -v
uv run pytest --cov=app --cov-report=term
uv run ruff check .
uv run ruff check --fix .
uv run ruff format .
uv run mypy app
uv run bandit -r app -c bandit.yaml
uv run alembic upgrade head
uv run alembic revision --autogenerate -m "add_items_table"
uv run fastapi dev                # dev server, entrypoint from pyproject.toml [tool.fastapi]
uv run uvicorn main:app --host 0.0.0.0 --port 8000   # prod-style run
uv run pre-commit run --all-files
```

The `Makefile` wraps all of these (`make test`, `make lint`, `make type-check`,
`make dev`, `make migrate`, ...) — prefer `make <target>` when a target
exists, since it's the canonical command for that action in this repo.

## Managing dependencies

Dependencies are declared in `pyproject.toml` under `[project.dependencies]`
(runtime) or `[dependency-groups.dev]` (dev-only: test, lint, type-check,
migration tooling). Never add a package by hand-editing those lists — always
use `uv add`/`uv remove` so `uv.lock` is regenerated and stays consistent.

```bash
uv add fastapi                 # add a runtime dependency
uv add --group dev pytest-mock # add a dev-only dependency
uv add "httpx>=0.28"           # add with a version constraint
uv remove some-package         # remove a dependency (updates uv.lock)
uv sync                        # install runtime deps only
uv sync --group dev            # install runtime + dev deps (normal local setup)
uv lock                        # re-resolve and refresh uv.lock without installing
uv lock --check                # verify uv.lock is still in sync with pyproject.toml (use in CI)
```

After `uv add`/`uv remove`, `uv.lock` changes automatically — stage and
commit it alongside the `pyproject.toml` change in the same commit.

## Python version

The interpreter version is pinned in `.python-version` (currently `3.13`).
`uv run`/`uv sync` will download and use that exact version automatically —
there's no need to have it pre-installed or to manage it with pyenv. If the
project needs to move to a new Python version, update `.python-version` and
`requires-python` in `pyproject.toml` together, then run `uv sync --group dev`
to rebuild the environment.

## Common tasks

- **First-time setup / after pulling changes to `pyproject.toml`**: `uv sync --group dev` (or `make install-dev`).
- **Run the test suite**: `uv run pytest -v` (or `make test`).
- **Run a single test file/case**: `uv run pytest app/health/tests/test_health.py -k test_health_check -v`.
- **Start the dev server**: `uv run fastapi dev` (or `make dev`) — serves on `http://127.0.0.1:8000` with autoreload; docs at `/docs`.
- **Lint + format before committing**: `uv run ruff check --fix . && uv run ruff format .` (or `make lint-fix && make format`).
- **Type-check**: `uv run mypy app` (or `make type-check`).
- **Create a migration after adding/changing a model**: `uv run alembic revision --autogenerate -m "message"` (or `make migrate-create name=message`), then review the generated file before applying it with `make migrate`.
- **Run an ad-hoc script inside the project's environment**: `uv run python scripts/some_script.py`.

## Things to avoid

- Don't run `pip install` — it writes into the wrong environment and won't
  update `uv.lock`, silently drifting the project out of sync.
- Don't manually activate `.venv` (`source .venv/bin/activate`) and then run
  bare `python`/`pytest` — use `uv run <command>` instead so the environment
  is always verified against the lockfile first.
- Don't edit `uv.lock` by hand; regenerate it via `uv lock`, `uv add`, or `uv remove`.
- Don't commit without `uv.lock` if a dependency changed — a `pyproject.toml`
  diff with no matching `uv.lock` diff means the lockfile is stale.
- Don't add heavy/optional dependencies (e.g. geospatial, ML, or cloud SDKs)
  to the base `[project.dependencies]` unless the domain code being added
  actually needs them at runtime — put tooling-only packages in the `dev`
  dependency group instead.

## Docker

The `Dockerfile` builder stage runs `uv sync --frozen --no-dev`, i.e. it
installs exactly what's in `uv.lock` (no re-resolution) and skips the dev
group. If a build fails there but `uv sync` works locally, it almost always
means `uv.lock` wasn't committed after a dependency change — run `uv lock`
locally and commit the result.
