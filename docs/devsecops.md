# DevSecOps pipeline

Two GitHub Actions workflows live in `.github/workflows`:

- `ci.yml` runs on every pull request and on pushes to `main`.
- `cd.yml` runs on pushes to `main` touching `backend/`, `frontend/`, `infra/`, or
  itself, and on manual dispatch. It deploys staging behind the `staging`
  GitHub environment.

Nothing in this document has been executed against Azure from this workspace.
The workflows are defined and YAML-validated locally; the Azure jobs are
unverified until they run in GitHub with the configuration below.

## CI gates

| Gate | Job | Fails the build when |
|------|-----|----------------------|
| ESLint | frontend | lint errors |
| TypeScript | frontend | `tsc --noEmit` errors |
| Vitest | frontend | any failing test |
| Vite build | frontend | production build fails |
| Ruff | backend | lint errors |
| Pytest + coverage | backend | tests fail or Alembic migrations fail on the Postgres service |
| Semgrep (`p/ci`) | security | a rule reports an error-severity finding |
| Gitleaks | security | a secret is found in the repo history (values are redacted) |
| `npm audit --audit-level=high` | security | high or critical advisory in frontend dependencies |
| `pip-audit` | security | known vulnerability in installed backend runtime dependencies |
| Trivy fs | security | unfixed CRITICAL/HIGH filesystem finding (`ignore-unfixed: true`) |
| `terraform fmt -check` | terraform | unformatted Terraform |
| `terraform validate` | terraform | invalid configuration per environment |
| TFLint | terraform | lint findings |
| Checkov | terraform | failed HIGH/CRITICAL check (`--hard-fail-on HIGH,CRITICAL`) |

The backend job starts `postgres:16`, creates `trovexa_test`, and runs the suite
with `TEST_DATABASE_URL`, so integration tests exercise real Postgres
constraints. Coverage is uploaded as the `backend-coverage` artifact.

CI uses `permissions: contents: read` only. No Azure credentials or OIDC token
is available to pull-request jobs.

## Deploy gates

`cd.yml`:

1. `build-and-push` — OIDC login, then `az acr build` for
   `trovexa-api:<sha>`/`:latest` and `trovexa-web:<sha>`/`:latest`. Images are
   built inside ACR; no registry password is used.
2. `deploy-staging` — runs in the `staging` GitHub environment (add required
   reviewers there to make it a manual gate), writes an `azurerm` backend block,
   initializes remote state with Entra ID auth, applies Terraform with
   `image_tag=<sha>`, then restarts the App Service from Terraform outputs.

Terraform authenticates with `ARM_USE_OIDC=true` and the same app registration
as `azure/login`. No client secret is stored.

## Required GitHub configuration

Repository secrets:

| Secret | Purpose |
|--------|---------|
| `AZURE_CLIENT_ID` | Entra app registration (federated, no secret) |
| `AZURE_TENANT_ID` | Entra tenant |
| `AZURE_SUBSCRIPTION_ID` | Target subscription |

Repository variables:

| Variable | Purpose |
|----------|---------|
| `ACR_NAME` | Registry name used by `az acr build` |
| `TF_STATE_RESOURCE_GROUP` | Resource group holding the state storage account |
| `TF_STATE_STORAGE_ACCOUNT` | Storage account for Terraform state |
| `TF_STATE_CONTAINER` | Blob container for Terraform state |

Environment: create `staging` in GitHub and add required reviewers so a
production-like apply cannot run unattended.

## One-time OIDC setup

1. Create an Entra app registration for GitHub Actions and record its client
   (application) ID and tenant ID.
2. Add federated credentials for this repository:
   - `repo:<owner>/<repo>:ref:refs/heads/main` for `build-and-push` on push.
   - `repo:<owner>/<repo>:environment:staging` for `deploy-staging`.
   - Add a `workflow_dispatch` run still presents the `main` ref subject, so the
     first credential covers it.
3. Grant the app registration these roles:
   - `AcrPush` on the registry.
   - `Contributor` on the target resource group(s).
   - `User Access Administrator` (or `Owner`) on the same scope so Terraform can
     create role assignments for the App Service identity.
   - `Key Vault Secrets Officer` on the subscription or the vault scope so
     Terraform can write the database secret.
   - `Storage Blob Data Contributor` on the state storage account (the Azurerm
     backend uses Entra ID auth: `use_azuread_auth=true`).
4. Add the secrets and variables in the tables above.
5. Create the state storage once (Terraform does not create its own backend):

   ```bash
   az group create -n <state-rg> -l <region>
   az storage account create -g <state-rg> -n <state-account> --sku Standard_LRS
   az storage container create --account-name <state-account> -n tfstate
   ```

6. Run the staging environment's `terraform apply` once manually (with
   approval). It creates the registry and App Service that `cd.yml` depends on.
   After that, pushes to `main` build, push, apply, and restart.

## Run the gates locally

Backend (from `backend/`, Windows venv shown):

```powershell
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\ruff check .
```

Integration suite against the Compose Postgres:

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

Security tools (not installed by default):

```powershell
semgrep scan --config p/ci --error --metrics=off .
docker run --rm -v "${PWD}:/repo" ghcr.io/gitleaks/gitleaks:latest detect --source /repo --redact
docker run --rm -v "${PWD}:/repo" aquasec/trivy:latest fs --severity CRITICAL,HIGH --exit-code 1 /repo
cd frontend; npm audit --audit-level=high
cd ..; pip install ./backend; pip-audit
```

Terraform (once `infra/terraform/environments/<env>` exists):

```powershell
terraform fmt -check -recursive infra/terraform
terraform -chdir=infra/terraform/environments/dev init -backend=false -input=false
terraform -chdir=infra/terraform/environments/dev validate
pip install checkov
checkov -d infra/terraform --framework terraform --hard-fail-on HIGH,CRITICAL
```

## Not executed

No workflow has run in GitHub. No image has been pushed to ACR, no Terraform
apply has run, and no `az webapp restart` has happened. Scanning results and
deployment state must come from a real run, not from this document.
