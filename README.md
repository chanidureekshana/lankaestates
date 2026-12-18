# lankaestates.com

Mobile-first land search for Sri Lanka. Phase 3 MVP, pilot in Uva Province.

## Layout

```
apps/api     FastAPI backend (Python 3.12)
apps/web     Next.js frontend (TypeScript)
infra        Terraform and deployment code
docs         Decision log, architecture notes, runbook
.github      CI workflows, PR template, CODEOWNERS
```

## Prerequisites

- Git, Docker Desktop, VS Code
- Python 3.12, Node.js 20 LTS or newer
- ODBC Driver 18 for SQL Server (needed to run the API outside Docker)

## First-time setup

```bash
cp .env.example .env            # local values only; never commit .env
pip install pre-commit
pre-commit install              # hooks now run on every commit
pre-commit run --all-files      # sanity check
docker compose up -d            # start SQL Server, Redis, and S3-compatible storage
docker compose ps               # check service status
docker compose up -d --build api # build and start the API
```

The Compose stack provides SQL Server, Redis, S3-compatible storage, and the
API. Data is kept in named Docker volumes. The storage API is available at
`http://localhost:9000` and its console at `http://localhost:9001`. The API is
available at `http://localhost:8000`; its interactive docs are at
`http://localhost:8000/docs`.

## Working rules

- Read the Phase 3 Context Pack section 2.4 (business rules) before changing anything.
- One small task per branch: `feat/m0-t3-api-skeleton`, `fix/...`, `chore/...`.
- Open a pull request into `main`; fill in the template; a human reviews every diff.
- Never commit secrets. Every new environment variable goes in `.env.example` and is
  described here.
- Record decisions in `docs/decisions.md`.

## Environment variables

See `.env.example`. Each service adds its own variables to this section when it introduces them.