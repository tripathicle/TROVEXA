# TROVEXA — Design & Implementation Plan

**Date:** 2026-12-04
**Status:** Proposed — awaiting approval
**Purpose:** A real, working e-commerce application that serves as a realistic
security-testing target for Azure three-tier architecture, Application Gateway
WAF_v2, DevSecOps pipelines, and application/API/database security controls.

---

## 1. Intent

Build TROVEXA, a lightweight but genuinely functional e-commerce app, then
deploy it (or a validated copy of its infrastructure) behind Azure Application
Gateway WAF_v2 in a three-tier network. The app is the target; it is **not** a
vulnerability scanner and it must not ship deliberate exploitable flaws in
normal functionality.

Success looks like:

- A user can register, log in, browse, search, add to cart, check out, view
  orders, and submit reviews.
- An admin can manage products, categories, inventory, and order status.
- Customers cannot reach admin functions (enforced server-side).
- The app runs locally with Docker Compose and passes automated tests.
- IaC validates and provisions the full Azure topology without public backend
  or database exposure by default.
- WAF detection can be exercised with **safe** lab endpoints that never execute
  payloads, and WAF logs can be correlated with backend request logs.
- Every claimed result is actually produced by a command I ran. No invented
  deployments or scan results.

## 2. Scope

### In scope
Customer module, admin module, RBAC, the 10 tables requested, REST API surface,
JWT auth with refresh rotation, catalog/cart/checkout/orders/reviews, admin
dashboard, security-lab and WAF-lab fixtures, structured logging, health probes,
Docker Compose, GitHub Actions pipeline, reusable Terraform modules + dev/staging
environments, WAF diagnostics to Log Analytics, KQL documentation, README.

### Non-goals
Payments/PCI, real email delivery, multi-tenant stores, wishlists/coupons,
Kubernetes, mobile apps, production-grade high availability beyond the requested
three-tier topology, a real SIEM, marketing content.

### Anti-goals
- Deliberately vulnerable production code paths.
- Fake findings, fake WAF results, or invented `terraform apply` output.
- Public database/back-office exposure by default.
- Executing OS commands, destructive SQL, SSRF, or DoS payloads from lab features.

## 3. Environment (verified)

| Tool | Status |
|------|--------|
| Node / npm | v24.0.1 / 11.3.0 |
| Python / pip | 3.13.5 / 25.1.1 |
| Docker CLI / Compose | 29.1.3 / v5.0.0-desktop.1 (daemon currently stopped) |
| Terraform / tflint | 1.14.3 / installed |
| Azure CLI | installed, logged in to "Azure subscription 1" |
| semgrep / gitleaks / trivy / checkov / hadolint | not installed locally (run in CI) |
| Existing repo | empty directory, not a git repo |

## 4. Architecture

### Local (Docker Compose)
```
browser -> frontend (Vite dev | nginx prod, :3000/:80)
        -> backend  (FastAPI/uvicorn, :8000)
        -> postgres (PostgreSQL 16, :5432)
```
Local dev can also run frontend and backend natively for faster iteration.

### Azure (three tiers)
```
Internet
  -> Public IP (static) -> Application Gateway WAF_v2 (public subnet)
       - HTTP :80 listener (lab) and optional HTTPS :443 listener
       - WAF policy: OWASP CRS managed rules + custom rules + rate limit
       - health probe -> /health, backend settings -> HTTPS 443
  -> App tier: App Service (Linux container, VNet integration)
       - inbound access restricted to the App Gateway public IP only
       - Key Vault references for DB connection + JWT signing key
  -> Data tier: PostgreSQL Flexible Server (delegated subnet, private DNS)
       - no public network access, TLS required
  Cross-cutting: Key Vault, ACR, Log Analytics, App Insights, diagnostic settings
```

**Hosting decision:** App Service (Linux container) over Container Apps. It is
the simpler fit for a three-tier VNet design, supports VNet integration and
inbound access restrictions, and keeps the backend off the public path except
for the App Gateway IP. Container Apps with internal ingress remains a viable
alternative if you prefer it.

**Important honesty boundary:** this machine has Azure credentials but running
`terraform apply` creates billable resources. I will only apply if you
explicitly authorize it. Otherwise Phase 8-10 deliver arm's-length artifacts:
`terraform fmt`/`validate`, `checkov`/`tflint` results, CI definitions, and
locally proven app behaviour. Anything Azure-only remains labelled "not executed"
until you say go.

## 5. Key technical decisions

| Area | Decision | Why |
|------|----------|-----|
| Backend ORM | SQLAlchemy 2.0 **sync** + psycopg 3 | Fewer failure modes than async; FastAPI runs sync endpoints in a threadpool; straightforward Alembic and `SELECT ... FOR UPDATE` |
| Config | `pydantic-settings`, env-driven | No secrets in code; per-environment config |
| Passwords | Argon2id (`argon2-cffi`) | Modern, maintained, no bcrypt/passlib compatibility issues |
| Tokens | Short-lived JWT access token (15 min, Authorization header); rotating refresh token (7 days) in `HttpOnly`/`Secure`/`SameSite=Lax` cookie scoped to `/api/auth` | Access tokens aren't CSRF-exposed; refresh/session can be revoked and rotated |
| Sessions | `refresh_tokens` table stores hashed token + family, rotation + reuse detection | Real session management, logout revocation, tested by security lab |
| CSRF | Double-submit token required on cookie-based `/refresh` and `/logout` | Access-token APIs aren't CSRF targets; cookie endpoints are |
| RBAC | `roles` + `users.role_id` (`customer`/`admin`); `require_admin` dependency | Server-side enforcement; single role is sufficient for the spec |
| Rate limiting | `slowapi` on auth endpoints (per IP+email), plus failed-login tracking; App Gateway rate-limit rule in Azure | Defence in depth; app-level limiter is best-effort across replicas |
| Frontend | React 18 + TS + Vite + Tailwind 3.4, React Router, TanStack Query, Axios | Stable, matches the requested stack; server state caching without Redux boilerplate |
| Auth state | Access token in memory only; bootstrapped via `/refresh`; no tokens in `localStorage` | Reduces XSS token theft |
| Testing | pytest + httpx against Postgres (CI service / compose); SQLite only for pure unit tests; Vitest + Testing Library | Integration tests must hit the real DB engine and constraints |
| Logging | JSON logs, request ID middleware, auth/audit events, no secrets/params in errors; OpenTelemetry -> App Insights | Correlate with WAF `X-Request-ID`/tracking headers |
| Hosting | App Service Linux container + access restrictions; WAF_v2 public tier; PG Flexible Server private | Matches requested three-tier and "no public backend/DB" |

## 6. Data model

Tables: `roles`, `users`, `categories`, `products`, `inventory`, `carts`,
`cart_items`, `orders`, `order_items`, `reviews`, plus `refresh_tokens` and
`auth_events` for real session/auth logging.

Key rules:
- FKs on every relationship, `ON DELETE` behaviour chosen deliberately
  (restrict products with orders; cascade cart items; set-null reviewer on
  account deletion is not offered, so restrict).
- Unique: user email (citext or lower-cased unique index), review per
  (user, product), cart per user (one active cart), inventory per product.
- Indexes: products(category_id), products(name trigram or lower), orders(user_id,
  created_at), cart_items(cart_id), reviews(product_id, created_at),
  refresh_tokens(user_id), auth_events(created_at, email).
- Money stored as `Numeric(10,2)`; quantities and stock as integers with
  `CHECK >= 0`; order item price is a snapshot.
- Checkout runs in one transaction with `SELECT ... FOR UPDATE` on inventory,
  rejects insufficient stock, creates order/items, clears cart.
- Soft-delete is not used; product delete is restricted when referenced by
  orders, otherwise allowed. Admin "delete" for unused products.

## 7. API surface

All specified endpoints, plus the minimum needed to satisfy stated features:

- Auth: `POST /api/auth/register`, `/login`, `/logout`, `/refresh`,
  `GET /me`, `POST /change-password`, `GET /csrf`.
- Products: `GET /api/products` (search, category, pagination, sort),
  `GET /api/products/{id}`, admin `POST/PUT/DELETE`.
- Categories: `GET /api/categories`, admin create/update/delete.
- Cart: `GET /api/cart`, `POST /api/cart/items`, `PATCH /api/cart/items/{id}`,
  `DELETE /api/cart/items/{id}`.
- Orders: `POST /api/orders`, `GET /api/orders`, `GET /api/orders/{id}`.
- Reviews: `GET /api/products/{id}/reviews`, `POST /api/products/{id}/reviews`.
- Admin: `GET /api/admin/dashboard`, `GET /api/admin/orders`,
  `PATCH /api/admin/orders/{id}`, `PATCH /api/admin/products/{id}/inventory`.
- Ops: `GET /health` (liveness, no DB), `GET /ready` (DB readiness).
- Security lab (dev/staging only): SQLi-safe probe, XSS echo/encoding,
  CSRF token demo, IDOR/BOLA ownership demo, JWT inspection, rate-limit demo,
  safe upload validation, path-traversal-safe resolver, CORS/headers inspection,
  input-validation demo.
- WAF lab (isolated only): metadata echo endpoints for SQLi, XSS, body
  inspection, header/protocol anomaly, custom rule and rate-limit checks.

All protected endpoints use the JWT dependency; admin endpoints additionally use
`require_admin`; order/cart/review queries are scoped to the authenticated user.

## 8. Security controls (normal app)

- Pydantic request/response models with length/format/range constraints.
- Argon2id hashing; password policy (min 12 chars, no truncation).
- Parameterized SQLAlchemy queries only; no string-built SQL.
- Output encoding handled by React; API returns JSON, never HTML interpolation.
- Security headers middleware: CSP, HSTS (HTTPS), `X-Content-Type-Options`,
  `X-Frame-Options`/`frame-ancestors`, `Referrer-Policy`, `Permissions-Policy`,
  and no `Server` version leakage.
- Explicit CORS allowlist from env; no `*` with credentials.
- Rate limits + login event logging; generic auth error messages; refresh reuse
  detection revokes the token family.
- Upload validation: size cap, MIME/extension allowlist, magic-byte check,
  in-memory only, never executed or served from the app origin.
- Path resolution constrained to a fixture directory with traversal rejection.
- Trusted-proxy handling for `X-Forwarded-For` only when enabled (App Gateway).
- Errors return safe messages; details stay in logs.
- Secrets only via env / Key Vault; `.env.example` contains no real secrets.

## 9. Security lab & WAF lab design (safe by construction)

- Enabled only when `ENVIRONMENT != production` **and** `ENABLE_SECURITY_LAB=true`
  (separate flag for WAF lab); disabled routes return 404.
- Fixtures use canned, non-destructive inputs. Nothing is executed: SQLi probes
  run parameterized queries; XSS probes are stored only in a dedicated lab table
  or returned JSON-encoded; uploads are validated and discarded; the path demo
  reads a fixture file under a fixed root; no outbound requests, no OS commands,
  no DoS.
- WAF lab endpoints return request metadata (escaped) so you can observe whether
  Application Gateway blocked or allowed the request. The UI provides the canned
  payloads and displays the actual HTTP response.
- The Security Lab page shows real responses only, never fabricated findings.

## 10. Repository layout

```
backend/
  app/{main.py,core,db,models,schemas,api,services,middleware}
  alembic/versions/
  tests/{unit,integration,security}
  pyproject.toml
frontend/
  src/{pages,components,features,lib,styles}
  tests/
  package.json / vite.config.ts / tailwind config
infra/terraform/
  modules/{resource-group,network,app-gateway,app-service,postgres,key-vault,log-analytics,diagnostics}
  environments/{dev,staging}/...
  backend.tf.example
docker-compose.yml
.github/workflows/{ci.yml,cd.yml,security.yml}
docs/{architecture,runbook,kql-queries,security-lab}
scripts/
README.md
```

## 11. Phases and exit criteria

Every phase ends with: run the relevant checks, report output honestly, note
outstanding issues.

1. **Skeleton** — repo, backend `/health`+`/ready`, React shell/pages, lint/typecheck
   build green.
2. **DB + auth** — schema, Alembic migration, register/login/refresh/logout/me,
   RBAC foundation; auth integration tests pass.
3. **Products/cart/orders** — catalog, search, categories, cart, transactional
   checkout, order history; tests pass against Postgres.
4. **Admin + RBAC** — dashboard, product/category/inventory/order management,
   customer-denied tests.
5. **Security controls + lab** — headers, CORS, rate limit, upload/path checks,
   security-lab UI/APIs, WAF-lab endpoints; security tests pass.
6. **Docker + local integration** — multi-stage images, compose with Postgres,
   smoke + integration tests against containers.
7. **CI/CD** — GitHub Actions with lint, tests, Semgrep, Gitleaks, npm/pip audit,
   Trivy, Terraform fmt/validate/TFLint/Checkov, build/push via OIDC, staging
   deploy gate; secrets never printed.
8. **Terraform Azure** — reusable modules + dev/staging envs, private DB,
   Key Vault, Log Analytics, diagnostics; `fmt`/`validate`/`tflint`/`checkov` pass.
9. **App Gateway WAF** — WAF policy, listeners, backend pool/settings, probes,
   routing, rate-limit/custom rules, TLS config; validate + document.
10. **WAF simulation & log verification** — local safe payload run against the
    app; KQL queries and correlation doc. Live Azure WAF results only if
    deployment is authorized.

## 12. Verification strategy

- Backend: `ruff check`, `pytest` (unit + integration with PostgreSQL),
  migration upgrade/downgrade on a clean DB.
- Frontend: `eslint`, `tsc --noEmit`, `vitest`, `vite build`.
- Security lab tests assert fixtures are disabled in production and never execute
  payloads; RBAC/IDOR/BOLA tests assert 403/404.
- Docker: `docker compose build`, `up`, `/health`+`/ready` smoke, integration
  suite against compose; then image scan in CI.
- Terraform: `fmt -check`, `init -backend=false`, `validate` per environment,
  `tflint`, `checkov`. `plan`/`apply` only with authorization.
- CI: run the same commands; CI is the authoritative check for tools not
  installed locally.

## 13. Risks and assumptions

- **Azure spend and credentials:** `apply` creates charged resources; requires
  explicit approval. No subscription IDs or secrets committed.
- **TLS/DNS:** App Gateway managed certificates need a custom domain. Default
  plan: HTTP listener for the lab plus optional HTTPS with a supplied certificate
  (Key Vault). Using a raw public IP with a managed cert is not possible.
- **App Service egress/ingress:** access restrictions by App Gateway public IP
  are the chosen isolation mechanism; a fully private backend would need private
  endpoints and custom DNS, which adds cost/complexity and is noted as an option.
- **Rate limiting across replicas:** in-memory limiter is per-instance; Azure WAF
  rate rules are the durable control.
- **Docker daemon** is currently stopped; Phase 6 needs Docker Desktop running.
- **Tool availability:** Semgrep/Gitleaks/Trivy/Checkov are CI-only locally.
- Scope is large; this is a multi-session build delivered phase by phase.

## 14. Open decisions for the human partner

1. Approve the plan and start Phase 1?
2. Authorize real Azure `terraform apply` (billable) at Phase 8-10, or stop at
   validated IaC + local verification?
3. App Service (recommended) vs Container Apps? Any custom domain/certificate
   for HTTPS, or HTTP-only lab listener first?
