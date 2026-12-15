# CLAUDE.md — project working agreement

Claude Code Local and Claude Cloud both read this file, so every AI session
starts with the same rules. Keep it short and current.

## 1. Golden rules (never override)

1. **Never read, print, copy or commit `.env` files or any credential file**
   (`.env*` except `*.example`, `*.pem`, `*.key`, broker/Dhan API tokens,
   Telegram tokens, account exports). Use `.env.example` to document variables.
2. **Never commit or push secrets.** If a secret ever gets staged, stop and
   tell the user; removing it from history is a human decision.
3. **Work on a feature branch only** — `feature/<slug>` or `claude/<slug>`.
   Never commit directly to `main`. Never force-push (`--force`,
   `--force-with-lease`) and never rewrite shared history.
4. **Never overwrite uncommitted work.** Do not run `git checkout -- .`,
   `git reset --hard`, `git clean -fd`, `git stash drop/clear`, or switch
   branches while the working tree is dirty. Ask the user first.
5. **No production access from an AI session.** Do not `ssh`, `scp`, `rsync`,
   deploy, restart containers, run migrations, or trigger `deploy.yml` /
   `rollback.yml` unless the user explicitly asks for that exact action in the
   current conversation.
6. **Never mark a task complete if tests failed.** If a check could not be run
   (for example no Docker on the Windows PC), say so explicitly and point to
   the CI job that will run it.
7. **Preserve existing behaviour, configuration and files.** Do not delete or
   rewrite unrelated code, configs, docs or `deploy/` assets.
8. **Do not invent credentials, hosts, ports, users or API details.** Ask.
9. **Commit attribution:** end commit messages with
   `Co-Authored-By: Claude Code <noreply@anthropic.com>` and PR descriptions
   with `🤖 Generated with [Claude Code](https://claude.com/claude-code)`.

## 2. Project facts

- **Project name:** Crypto Arbitrage Universe (GitHub `sameer9patel/crypto-arbitrage-universe`)
- **Production host / user / dir:** not assigned — no VPS deployment target configured for this repo yet (see DEPLOYMENT_RUNBOOK.md)
- **Runtime:** Python (3.12 in CI; version not pinned) — FastAPI, uvicorn, SQLAlchemy, asyncpg, aiosqlite, redis, aiohttp, httpx, pydantic, prometheus-client, websockets (`backend/requirements.txt`) · Node 22 in CI · frontend Vite + React + TypeScript (`frontend/package.json`, `package-lock.json` present)
- **Databases:** PostgreSQL (asyncpg), SQLite (aiosqlite; local `arbitrage.db` at repo root), Redis
- **Entry points:** `backend/app/api/main.py` (FastAPI; routers in `backend/app/api/routes/`, websockets in `backend/app/api/ws/`), `frontend/` (Vite SPA)

## 3. Layout

- `backend/` — FastAPI app in `backend/app/` (`adapters/`, `api/`, `core/`, `services/`, `tasks/`); pytest suite in `backend/tests/`; requirements in `backend/requirements.txt`. Ad-hoc scripts directly under `backend/` (`test_all_endpoints.py`, `verify_*.py`, etc.) are manual tools, not part of the pytest suite.
- `frontend/` — React + TS UI (Vite, Tailwind); build script is `tsc && vite build`
- `deploy/` — `docker-compose.yml`, `Dockerfile.backend`, `Dockerfile.frontend`, `nginx.conf`, `prometheus/`, `grafana/`, `k8s/`. Existing config — do not rewrite without approval. Note: the compose file publishes DB, Redis and internal ports on the host; flag this to the user before any VPS deployment rather than changing it yourself.
- `deploy/scripts/akp_remote_deploy.sh` — VPS deploy helper used by `deploy.yml` / `rollback.yml` (not yet configured for this repo)
- `.github/workflows/` — `ci.yml` (tests), `docker-build.yml`, `deploy.yml`, `rollback.yml`
- `.claude/settings.json` — Claude Code deny/ask/allow rules for this repo

## 4. Commands

| Purpose | Command |
| --- | --- |
| Python tests | `cd backend && python -m pytest tests -q` (same command CI runs) |
| Frontend install | `cd frontend && npm ci` |
| Frontend production build | `cd frontend && npm run build` |
| Lint / typecheck | no separate lint config; TypeScript typecheck runs as `tsc` inside `npm run build` |
| Compose validation | runs in CI (`docker compose config -q` on `deploy/docker-compose.yml`); no Docker on the Windows PC |

CI jobs: `secret-guard`, `python-tests` (from `backend/`, `backend/requirements.txt`),
`frontend-build` (Node 22), `docker-config` all run; `docker-build` builds
`deploy/Dockerfile.backend` and `deploy/Dockerfile.frontend`. Run the same
commands locally where the toolchain exists.

## 5. Branch / PR workflow

1. `git fetch origin` and read the latest `origin/main` before branching.
2. `git switch -c feature/<short-slug> origin/main` (or `claude/<slug>`).
3. Make focused changes; run the commands above.
4. `git push -u origin <branch>` and open a PR with:
   - what changed and why,
   - exact test commands run and their outcome,
   - anything not verified (e.g. Docker build — runs in CI),
   - `🤖 Generated with [Claude Code](https://claude.com/claude-code)`.
5. Check `gh pr checks` before saying the work is done. Green CI + review by
   the user is required before merge. The AI never merges (`gh pr merge`) itself.

## 6. Definition of done

A task is complete only when: changed files are on a feature branch, the test
gates in §4 pass (locally or in CI), the PR summary lists the evidence, and
no secrets or `.env` files appear in the diff.

## 7. Ask the user before

- Installing or upgrading dependencies, or changing lockfiles broadly.
- Changing schemas, migrations, `deploy/` scripts, workflows or `.claude/settings.json`.
- Touching anything under `/etc/`, systemd units, or production data.
- Deleting files, branches, Docker volumes or database rows.
- Pushing branches, opening PRs, merging, or running any GitHub workflow.
