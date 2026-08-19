# agentic-fastapi

An AI-ready FastAPI backend template: a layered architecture (routes →
services → repositories → models), `uv`-based tooling, and Claude Code
skills/agents/hooks so an AI assistant can build business logic on top
consistently. See [AGENTS.md](./AGENTS.md) for the conventions and
architecture, and [CLAUDE.md](./CLAUDE.md) for the Claude Code entry point.

## Quick start

```bash
uv sync --group dev          # install runtime + dev dependencies
cp .env.example .env         # configure DB credentials (Postgres)
uv run alembic upgrade head  # apply migrations (none yet, but wires the DB)
uv run fastapi dev           # start the dev server -> http://127.0.0.1:8000/docs
```

Or via `make`: `make install-dev`, `make dev`, `make test`, `make lint`,
`make type-check`. Run `make help` for the full list.

See `.claude/skills/uv/SKILL.md` for how dependencies and commands are
managed with `uv` in this repo.