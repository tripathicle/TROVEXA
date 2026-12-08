# TROVEXA

A working e-commerce application built as a realistic security-testing target for
Azure three-tier architecture, Application Gateway WAF_v2, DevSecOps pipelines,
and application/API/database security controls.

> Setup, architecture, verification results, and security-lab usage are documented
> incrementally as each phase lands. See `docs/superpowers/specs/` and
> `docs/superpowers/plans/` for the approved design and implementation plan.

## Status

Phases 1–7 are implemented locally: customer and admin modules with RBAC, JWT
sessions, PostgreSQL schema and migrations, security controls, the
development-only Security Lab and WAF Lab, multi-stage container images, a
Compose stack, CI/CD workflows, and pipeline documentation.

Verified locally: backend unit/integration suites against PostgreSQL, frontend
lint/typecheck/tests/build, both images build, and the Compose stack passes
`/health` and `/ready`. Azure provisioning, ACR pushes, and live WAF tests have
not been executed and require explicit approval.

## Run locally

```powershell
copy .env.example .env   # optional; the compose defaults work locally
docker compose build
docker compose up -d
powershell -File .\scripts\smoke.ps1
```

Open http://localhost:3000. Nginx serves the SPA and proxies `/api`, `/health`,
and `/ready` to the backend; PostgreSQL stays on `localhost:5432`.

Seed the development fixtures (idempotent):

```powershell
docker compose exec backend python -m app.db.seed
```

Seed logins: `admin@trovexa.dev`, `customer@trovexa.dev`, `other@trovexa.dev`,
all with password `Customer123!Pass`.

The Security Lab is enabled by default in the local Compose stack. Lab endpoints
return 404 unless their flag is set and the environment is not production.

## Verify

Backend (from `backend/`):

```powershell
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\ruff check .
```

The integration suite expects `trovexa_test` on the Compose Postgres:

```powershell
$env:TEST_DATABASE_URL = "postgresql+psycopg://trovexa:trovexa@localhost:5432/trovexa_test"
.\.venv\Scripts\python -m pytest tests -v
```

Frontend (from `frontend/`):

```powershell
npm run lint
npm run typecheck
npx vitest run
npm run build
```

## DevSecOps

CI gates: frontend lint/typecheck/tests/build; backend Ruff, pytest with a
Postgres service and coverage; Semgrep, Gitleaks, `npm audit`, `pip-audit`, Trivy;
Terraform fmt/validate, TFLint, Checkov.

CD builds and pushes `trovexa-api` and `trovexa-web` to ACR with OIDC, applies
staging Terraform from remote state, and restarts the App Service.

Required repository secrets and variables:

| Name | Kind |
|------|------|
| `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID` | secrets |
| `ACR_NAME` | variable |
| `TF_STATE_RESOURCE_GROUP`, `TF_STATE_STORAGE_ACCOUNT`, `TF_STATE_CONTAINER` | variables |

Protect the `staging` GitHub environment with required reviewers. Full gate
details, local commands, OIDC federated-credential setup, role assignments, and
the one-time state bootstrap are in [`docs/devsecops.md`](docs/devsecops.md).

## Not executed

No Azure deployment, ACR push, or live WAF scan has run. No billing action was
taken. The Terraform environments land in Phase 8; until then the CI Terraform
job fails because `infra/terraform` does not exist yet.
