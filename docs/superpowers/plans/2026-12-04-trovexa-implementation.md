# TROVEXA Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a working three-tier e-commerce app (React + FastAPI + PostgreSQL) with real auth/RBAC, development-only security and WAF labs, Docker Compose, a DevSecOps pipeline, and validated Azure Terraform for App Gateway WAF_v2.

**Architecture:** Monorepo. FastAPI serves `/api/*` and `/health`; React SPA talks to it through a same-origin `/api` proxy. PostgreSQL is the only datastore. Azure topology is WAF_v2 (public subnet) → App Service (private inbound, VNet-integrated) → PostgreSQL Flexible Server (private). Security/WAF lab routes are gated off in production and never execute payloads.

**Tech Stack:** React 18, TypeScript, Vite, Tailwind 3.4, TanStack Query, Axios; FastAPI, SQLAlchemy 2.0 (sync), psycopg 3, Alembic, Pydantic v2, PyJWT, argon2-cffi, slowapi; PostgreSQL 16; pytest; Vitest/Testing Library; Docker/Compose; GitHub Actions; Terraform 1.14 + azurerm.

**Spec:** `docs/superpowers/specs/2026-12-04-trovexa-design.md`

## Global Constraints

- No secrets, subscription IDs, or account IDs in source or logs.
- Lab routes return 404 unless `ENVIRONMENT != production` AND their flag (`ENABLE_SECURITY_LAB` / `ENABLE_WAF_LAB`) is true.
- Labs never execute OS commands, destructive SQL, SSRF, or DoS; uploads are validated and discarded.
- All money is `Decimal`/`Numeric(10,2)`; all stock/quantity integers `>= 0`.
- Protected endpoints require a Bearer access token; admin endpoints additionally require `require_admin`.
- All customer-scoped queries filter by the authenticated user id.
- Migrations are Alembic-only; no `create_all` in production startup.
- Local verification only: no `terraform apply` / ACR push / live Azure WAF run without explicit approval.

## Review Focus

These are the failure modes most likely to hurt a real user; each gets a test in the owning task.

1. **Concurrent checkout overselling** — two checkouts for the last item must not both succeed (Task 11).
2. **Refresh-token reuse** — replaying a rotated token must revoke the family and return 401 (Task 7).
3. **Cross-user data access** — order/cart/lab records must never leak to another user (Tasks 10, 11, 18).
4. **Lab exposure in production** — lab endpoints must 404 when disabled or in production (Tasks 18, 19).
5. **Stored/reflected XSS** — user content must be returned JSON-encoded and rendered as text, never as HTML (Tasks 18, 20).

---

## Phase 1 — Skeleton

### Task 1: Repository bootstrap

**Files:**
- Create: `.gitignore`, `.editorconfig`, `README.md`, `docs/`
- Create: `scripts/` (empty placeholder is avoided; scripts added in later tasks)

**Interfaces:**
- Produces: a git repo at the workspace root with ignored `node_modules`, `.venv`, `dist`, `.env`, `*.tfstate`, `__pycache__`.

- [ ] **Step 1: Initialise git and create ignores/config**

```bash
git init
git branch -M main
```

`.gitignore` must cover: `node_modules/`, `dist/`, `.venv/`, `__pycache__/`, `.pytest_cache/`, `.ruff_cache/`, `.env`, `*.local`, `*.tfstate*`, `.terraform/`, `*.log`, coverage output, `frontend/coverage/`.

- [ ] **Step 2: Verify clean tree and config**

Run: `git status --short` and `Get-Content .gitignore`
Expected: only the new files; ignore rules listed.

- [ ] **Step 3: Commit**

```bash
git add .gitignore .editorconfig README.md docs
git commit -m "chore: bootstrap TROVEXA repository"
```

### Task 2: Backend skeleton with health probes

**Files:**
- Create: `backend/pyproject.toml`, `backend/app/__init__.py`, `backend/app/main.py`
- Create: `backend/app/core/config.py`, `backend/app/core/logging.py`
- Create: `backend/app/middleware/request_id.py`, `backend/app/middleware/__init__.py`
- Create: `backend/app/api/__init__.py`, `backend/app/api/router.py`, `backend/app/api/routes/__init__.py`, `backend/app/api/routes/health.py`
- Create: `backend/app/db/base.py`, `backend/app/db/__init__.py`
- Test: `backend/tests/unit/test_health.py`

**Interfaces:**
- `Settings` fields: `environment: Literal["development","staging","production"]`, `debug: bool`, `database_url: str`, `jwt_secret: str`, `jwt_algorithm: str = "HS256"`, `access_token_minutes: int = 15`, `refresh_token_days: int = 7`, `cors_origins: list[str] = []`, `enable_security_lab: bool = False`, `enable_waf_lab: bool = False`, `trust_proxy_headers: bool = False`, `cookie_secure: bool = True`, `rate_limit_enabled: bool = True`, `applicationinsights_connection_string: str | None = None`, `upload_max_bytes: int = 2_000_000`.
- `get_settings() -> Settings` (cached).
- `create_app() -> FastAPI`.
- `GET /health -> {"status":"ok"}`, `GET /ready -> {"status":"ready"}` or 503.
- Request ID middleware sets `X-Request-ID` response header and a contextvar.

- [ ] **Step 1: Write failing health test**

```python
def test_health_ok(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}
    assert res.headers["X-Request-ID"]
```

- [ ] **Step 2: Run and verify failure**

Run: `cd backend; pytest tests/unit/test_health.py -v`
Expected: FAIL (no `client` fixture / app import).

- [ ] **Step 3: Implement settings, logging, middleware, health routes**

Use `pydantic-settings` with `env_file=".env"`, `case_sensitive=False`. Log JSON lines with `timestamp, level, logger, message, request_id`. `/ready` runs `SELECT 1`; on exception return 503.

- [ ] **Step 4: Add conftest `client` fixture and run tests**

`backend/tests/conftest.py`: set `DATABASE_URL` to `sqlite+pysqlite:///:memory:` for unit tests via `monkeypatch` before importing app, or override `get_db`. Test must pass.
Run: `cd backend; ruff check .; pytest tests/unit/test_health.py -v`
Expected: ruff clean; 1 passed.

- [ ] **Step 5: Commit**

```bash
git add backend
git commit -m "feat(backend): FastAPI skeleton with health probes and request IDs"
```

### Task 3: Frontend skeleton with routing and Tailwind

**Files:**
- Create: `frontend/package.json`, `frontend/vite.config.ts`, `frontend/tsconfig*.json`, `frontend/index.html`
- Create: `frontend/tailwind.config.js`, `frontend/postcss.config.js`, `frontend/eslint.config.js`
- Create: `frontend/src/main.tsx`, `frontend/src/App.tsx`, `frontend/src/index.css`
- Create: `frontend/src/components/Layout.tsx`, `frontend/src/components/Navbar.tsx`
- Create: `frontend/src/pages/` placeholders for all 13 requested pages
- Create: `frontend/src/lib/api.ts`, `frontend/src/lib/types.ts`
- Test: `frontend/src/tests/app.test.tsx`, `frontend/vitest.setup.ts`

**Interfaces:**
- `api` Axios instance with `baseURL: "/api"`, `withCredentials: true`, response interceptor that attaches `Authorization: Bearer <token>` from an in-memory `tokenStore`.
- Routes: `/`, `/login`, `/register`, `/products`, `/products/:id`, `/cart`, `/checkout`, `/profile`, `/orders`, `/orders/:id`, `/admin`, `/admin/products`, `/admin/orders`, `/admin/categories`, `/security-lab`.
- `Layout` renders `Navbar` + `<Outlet />`.

- [ ] **Step 1: Write failing render test**

```tsx
it("renders the TROVEXA brand and home page", () => {
  render(<MemoryRouter><App /></MemoryRouter>);
  expect(screen.getByText(/TROVEXA/i)).toBeInTheDocument();
});
```

- [ ] **Step 2: Run and verify failure**

Run: `cd frontend; npm test -- --run`
Expected: FAIL (app missing).

- [ ] **Step 3: Scaffold app**

Use Vite React-TS structure. Tailwind content globs `./src/**/*.{ts,tsx}`. Placeholder pages must be real components (heading + short copy), not `<div>TODO</div>`.

- [ ] **Step 4: Verify lint, types, test, build**

Run: `cd frontend; npm run lint; npm run typecheck; npm test -- --run; npm run build`
Expected: all exit 0.

- [ ] **Step 5: Commit**

```bash
git add frontend
git commit -m "feat(frontend): React skeleton with routes and Tailwind"
```

---

## Phase 2 — Database and Authentication

### Task 4: ORM models and initial migration

**Files:**
- Create: `backend/app/models/{__init__,user,catalog,cart,order,review,lab}.py`
- Create: `backend/app/db/base.py` (Base, engine, SessionLocal, `get_db`)
- Create: `backend/alembic.ini`, `backend/alembic/env.py`, `backend/alembic/script.py.mako`, `backend/alembic/versions/0001_initial.py`
- Test: `backend/tests/integration/test_schema.py`

**Interfaces:**
- Models: `Role`, `User`, `RefreshToken`, `AuthEvent`, `Category`, `Product`, `Inventory`, `Cart`, `CartItem`, `Order`, `OrderItem`, `Review`, `LabItem`, `LabNote`.
- Table/column decisions from spec §6; enums: `OrderStatus(str, Enum)` = `pending, paid, processing, shipped, delivered, cancelled`.
- `get_db() -> Generator[Session, None, None]`.

- [ ] **Step 1: Write failing schema test**

```python
def test_schema_has_required_tables_and_constraints(db):
    names = set(inspect(db.bind).get_table_names())
    assert {"users","roles","products","categories","carts","cart_items",
            "orders","order_items","reviews","inventory"} <= names
    assert db.execute(text("SELECT 1 FROM information_schema.tables WHERE table_name='refresh_tokens'")).scalar()
    # unique user email and review (user_id, product_id) exist
```

- [ ] **Step 2: Run against Postgres and verify failure**

Run: `docker compose up -d db` (or local PG), `$env:TEST_DATABASE_URL="postgresql+psycopg://trovexa:trovexa@localhost:5432/trovexa_test"; cd backend; pytest tests/integration/test_schema.py -v`
Expected: FAIL (tables absent).

- [ ] **Step 3: Implement models and migration**

Use integer PKs, `Numeric(10,2)`, `DateTime(timezone=True)`, `func.now()`. Add FKs and unique constraints from spec. Migration `0001_initial` creates tables in dependency order and adds indexes: `products(category_id)`, `products(is_active)`, `orders(user_id, created_at)`, `cart_items(cart_id)`, `reviews(product_id, created_at)`, `refresh_tokens(user_id)`, `auth_events(created_at, email)`.

- [ ] **Step 4: Apply migration and run test**

Run: `alembic upgrade head; pytest tests/integration/test_schema.py -v`
Expected: PASS. Also run `alembic downgrade base` then `upgrade head` once to prove reversibility.

- [ ] **Step 5: Commit**

```bash
git add backend/app/models backend/app/db backend/alembic.ini backend/alembic backend/tests/integration
git commit -m "feat(db): schema models and initial Alembic migration"
```

### Task 5: Development seed fixtures

**Files:**
- Create: `backend/app/db/seed.py`
- Test: `backend/tests/integration/test_seed.py`

**Interfaces:**
- `seed_development_data(db: Session) -> None` idempotent (safe to run repeatedly).
- Creates roles `customer`, `admin`; users `admin@trovexa.dev` / `Customer123!Pass` and `customer@trovexa.dev` / `Customer123!Pass`; second customer `other@trovexa.dev`; 4 categories; 12 products with inventory; one cart item; 2 lab items and 1 lab note owned by the seeded users.
- CLI: `python -m app.db.seed`; refuses when `ENVIRONMENT=production`.

- [ ] **Step 1: Write failing seed test**

```python
def test_seed_is_idempotent(db):
    seed_development_data(db); seed_development_data(db)
    assert db.scalar(select(func.count()).select_from(User)) == 3
    assert db.scalar(select(func.count()).select_from(Product)) == 12
```

- [ ] **Step 2: Run and verify failure**

Run: `pytest tests/integration/test_seed.py -v`
Expected: FAIL (function missing).

- [ ] **Step 3: Implement seed**

Use argon2 hashing for fixture passwords. Product names/prices realistic (e.g., "Aurora Wireless Headphones", `129.99`). Document fixtures as development-only in README and seed docstring.

- [ ] **Step 4: Verify**

Run: `pytest tests/integration/test_seed.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app/db/seed.py backend/tests/integration/test_seed.py
git commit -m "feat(db): idempotent development fixtures"
```

### Task 6: Password hashing, JWT, and validation primitives

**Files:**
- Create: `backend/app/core/security.py`
- Create: `backend/app/schemas/auth.py`
- Test: `backend/tests/unit/test_security.py`

**Interfaces:**
- `hash_password(password: str) -> str` (argon2id), `verify_password(password: str, hash: str) -> bool`.
- `validate_password_strength(password: str) -> None` raises `ValueError` if < 12 chars or lacks 3 of {lower, upper, digit, symbol}.
- `create_access_token(subject: str, role: str, expires_delta: timedelta | None = None) -> str` with claims `sub, role, type="access", iat, exp, jti`.
- `decode_token(token: str) -> dict` raises `TokenError`.
- `new_refresh_token() -> tuple[str, str]` returns `(raw, sha256_hex)`; `hash_refresh_token(raw: str) -> str`.
- Pydantic: `RegisterRequest(email: EmailStr, password: str, full_name: str)`, `LoginRequest(email, password)`, `TokenResponse(access_token, token_type="bearer")`, `UserResponse(id, email, full_name, role)`.

- [ ] **Step 1: Write failing tests**

```python
def test_password_hash_roundtrip(): ...
def test_password_policy_rejects_short(): ...
def test_jwt_roundtrip_and_tamper(): ...
def test_expired_token_raises(): ...
def test_refresh_token_hash_is_sha256(): ...
```

- [ ] **Step 2: Run and verify failure**

Run: `pytest tests/unit/test_security.py -v`
Expected: FAIL (imports missing).

- [ ] **Step 3: Implement primitives**

Use `argon2.PasswordHasher`, `jwt.encode/decode` with `aud`/`iss` optional but set `type="access"`. Never log tokens or passwords.

- [ ] **Step 4: Verify**

Run: `ruff check .; pytest tests/unit/test_security.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app/core/security.py backend/app/schemas/auth.py backend/tests/unit/test_security.py
git commit -m "feat(auth): argon2 hashing, password policy, JWT primitives"
```

### Task 7: Auth API and refresh-token sessions

**Files:**
- Create: `backend/app/services/auth_service.py`
- Create: `backend/app/api/routes/auth.py`, `backend/app/api/deps.py`, `backend/app/core/rate_limit.py`
- Modify: `backend/app/api/router.py`, `backend/app/main.py`
- Test: `backend/tests/integration/test_auth.py`

**Interfaces:**
- Endpoints: `POST /api/auth/register` 201; `POST /api/auth/login` 200; `POST /api/auth/refresh` 200; `POST /api/auth/logout` 204; `GET /api/auth/me` 200; `POST /api/auth/change-password` 204; `GET /api/auth/csrf` 200.
- Cookies: `refresh_token` (HttpOnly, Secure per settings, SameSite=Lax, path `/api/auth`), `csrf_token` (readable, path `/`).
- `POST /refresh` and `/logout` require `X-CSRF-Token` matching the `csrf_token` cookie, else 403.
- `get_current_user(credentials = Depends(bearer), db = Depends(get_db)) -> User`.
- `require_admin(user = Depends(get_current_user)) -> User` (403 for non-admin).
- Access token not returned in cookies. Refresh rotates; reuse of an old token revokes the whole family.
- Rate limit login/register/refresh with slowapi; return 429.

- [ ] **Step 1: Write failing integration tests**

```python
def test_register_login_me_refresh_logout(client, db): ...
def test_refresh_reuse_revokes_family(client, db): ...
def test_refresh_requires_csrf(client): ...
def test_change_password_revokes_sessions(client, db): ...
def test_login_rate_limit_returns_429(client): ...
def test_duplicate_email_conflicts(client): ...
```

- [ ] **Step 2: Run and verify failure**

Run: `pytest tests/integration/test_auth.py -v`
Expected: FAIL (routes missing).

- [ ] **Step 3: Implement service + routes + dependencies**

Login logs `AuthEvent(success=True/False)` with email, IP (trusted-proxy aware), user agent. Generic error `Invalid email or password`. Refresh: look up hash; if revoked/expired -> 401 and revoke family; issue new pair; mark old replaced. Logout revokes current token. Change password requires current password, revokes all user tokens.

- [ ] **Step 4: Verify**

Run: `ruff check .; pytest tests/integration/test_auth.py -v`
Expected: PASS (including 429 and 401 reuse).

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/auth_service.py backend/app/api backend/app/core/rate_limit.py backend/app/main.py backend/tests/integration/test_auth.py
git commit -m "feat(auth): JWT auth, rotating refresh sessions, CSRF, rate limiting"
```

### Task 8: RBAC guard baseline

**Files:**
- Create: `backend/app/api/routes/admin.py` (stub `/api/admin/dashboard`)
- Test: `backend/tests/integration/test_rbac.py`

**Interfaces:**
- `GET /api/admin/dashboard` requires admin; returns `{"product_count": int, "order_count": int}`.

- [ ] **Step 1: Write failing tests**

```python
def test_customer_cannot_access_admin(client, customer_headers):
    assert client.get("/api/admin/dashboard", headers=customer_headers).status_code == 403

def test_admin_can_access_admin(client, admin_headers):
    assert client.get("/api/admin/dashboard", headers=admin_headers).status_code == 200

def test_anonymous_admin_is_401(client):
    assert client.get("/api/admin/dashboard").status_code == 401
```

- [ ] **Step 2: Run and verify failure**

Run: `pytest tests/integration/test_rbac.py -v`
Expected: FAIL.

- [ ] **Step 3: Implement stub with `require_admin`**

- [ ] **Step 4: Verify**

Run: `pytest tests/integration/test_rbac.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app/api/routes/admin.py backend/tests/integration/test_rbac.py
git commit -m "feat(auth): enforce admin role on admin routes"
```

---

## Phase 3 — Products, Cart, Orders, Reviews

### Task 9: Catalog read APIs

**Files:**
- Create: `backend/app/services/catalog_service.py`, `backend/app/schemas/product.py`
- Create: `backend/app/api/routes/products.py`, `backend/app/api/routes/categories.py`
- Test: `backend/tests/integration/test_products.py`

**Interfaces:**
- `GET /api/products?q=&category=&page=1&page_size=12&sort=name|price_asc|price_desc|newest` -> `{items: ProductSummary[], total, page, page_size}`.
- `GET /api/products/{id}` -> `ProductDetail` (includes category, stock, avg_rating, review_count) or 404.
- `GET /api/categories` -> list ordered by name.
- Only `is_active=True` products are public.

- [ ] **Step 1: Write failing tests** covering search, category filter, pagination, sort, 404, inactive hidden.
- [ ] **Step 2: Run and verify failure.**
- [ ] **Step 3: Implement with SQLAlchemy `select`, parameterized `ilike`, and aggregate rating.**
- [ ] **Step 4: Verify** with `pytest tests/integration/test_products.py -v`.
- [ ] **Step 5: Commit.**

### Task 10: Shopping cart

**Files:**
- Create: `backend/app/services/cart_service.py`, `backend/app/schemas/cart.py`
- Create: `backend/app/api/routes/cart.py`
- Test: `backend/tests/integration/test_cart.py`

**Interfaces:**
- `GET /api/cart` -> `{id, items: [{id, product_id, name, unit_price, quantity, line_total, stock}], subtotal}`.
- `POST /api/cart/items {product_id, quantity}` -> 201/200; quantity 1..99; rejects inactive product or quantity > stock (409).
- `PATCH /api/cart/items/{id} {quantity}`; `DELETE /api/cart/items/{id}` -> 204.
- Cart/item ownership enforced; other users' item ids return 404.

- [ ] **Step 1: Write failing tests** including cross-user item deletion and stock cap.
- [ ] **Step 2: Run and verify failure.**
- [ ] **Step 3: Implement one-active-cart-per-user, upsert item quantities.**
- [ ] **Step 4: Verify.**
- [ ] **Step 5: Commit.**

### Task 11: Transactional checkout and orders

**Files:**
- Create: `backend/app/services/order_service.py`, `backend/app/schemas/order.py`
- Create: `backend/app/api/routes/orders.py`
- Test: `backend/tests/integration/test_orders.py`

**Interfaces:**
- `POST /api/orders {shipping_address}` -> 201 `OrderDetail`; status `paid` (simulated payment).
- In one transaction: lock cart rows and inventory with `SELECT ... FOR UPDATE`, reject empty cart (400), insufficient stock (409), snapshot `product_name`/`unit_price`, decrement `inventory.quantity`, create `order` + `order_items`, delete cart items. On any error rollback.
- `GET /api/orders` -> own orders newest first.
- `GET /api/orders/{id}` -> own order or 404.
- Order totals computed server-side; client totals ignored.

- [ ] **Step 1: Write failing tests**

```python
def test_checkout_decrements_stock_and_clears_cart(...)
def test_checkout_rejects_insufficient_stock(...)
def test_second_checkout_on_sold_out_item_fails(...)  # proves no oversell
def test_order_detail_is_scoped_to_owner(...)
```

- [ ] **Step 2: Run and verify failure.**
- [ ] **Step 3: Implement the transaction and endpoints.**
- [ ] **Step 4: Verify**; also inspect that a failure leaves stock and cart unchanged.
- [ ] **Step 5: Commit.**

### Task 12: Product reviews

**Files:**
- Create: `backend/app/services/review_service.py`, `backend/app/schemas/review.py`
- Create: `backend/app/api/routes/reviews.py`
- Test: `backend/tests/integration/test_reviews.py`

**Interfaces:**
- `GET /api/products/{id}/reviews?page=&page_size=` -> `{items, total}` newest first.
- `POST /api/products/{id}/reviews {rating: int 1..5, title: str?, body: str}` -> 201; one review per user/product (409); requires purchase? No (spec does not require it), document that.
- Response includes reviewer display name only (no email).

- [ ] **Step 1: Write failing tests** (create, duplicate, rating bounds, list).
- [ ] **Step 2: Run and verify failure.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Verify.**
- [ ] **Step 5: Commit.**

### Task 13: Frontend auth and catalog

**Files:**
- Create: `frontend/src/lib/auth.tsx`, `frontend/src/lib/queryClient.ts`, `frontend/src/components/{Spinner,ErrorBanner,ProductCard,Pagination}.tsx`
- Replace: `frontend/src/pages/{Home,Login,Register,Products,ProductDetail}.tsx`
- Test: `frontend/src/tests/auth-catalog.test.tsx`

**Interfaces:**
- `AuthProvider` bootstraps via `POST /auth/refresh`; exposes `{user, login, register, logout, loading}`.
- Access token held in module memory (`tokenStore`); never localStorage.
- Login page posts JSON credentials; on success routes to `/products`.
- Products page reads URL search params (`q`, `category`, `page`) and renders grid + pagination.
- Product detail adds to cart and requires login.

- [ ] **Step 1: Write failing tests** (render products from mocked API, login calls API, protected route redirect).
- [ ] **Step 2: Run and verify failure.**
- [ ] **Step 3: Implement with TanStack Query and React Router.**
- [ ] **Step 4: Verify lint/typecheck/test/build.**
- [ ] **Step 5: Commit.**

### Task 14: Frontend cart, checkout, orders, profile

**Files:**
- Replace: `frontend/src/pages/{Cart,Checkout,Profile,Orders,OrderDetail}.tsx`
- Create: `frontend/src/components/ProtectedRoute.tsx`
- Test: `frontend/src/tests/purchase-flow.test.tsx`

**Interfaces:**
- Cart page shows line totals and update/remove actions.
- Checkout submits shipping address to `POST /orders`; on success navigates to `/orders/:id` and clears cart query.
- Profile shows email/role/full name and password-change form.
- Orders list/detail are scoped by the API; no client-side trust.
- `ProtectedRoute` redirects anonymous users to `/login?next=...`.

- [ ] **Step 1: Write failing flow test** (cart -> checkout -> order confirmation with mocked API).
- [ ] **Step 2: Run and verify failure.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Verify.**
- [ ] **Step 5: Commit.**

---

## Phase 4 — Admin and RBAC

### Task 15: Admin backend

**Files:**
- Create: `backend/app/services/admin_service.py`, `backend/app/schemas/admin.py`
- Replace: `backend/app/api/routes/admin.py`
- Modify: `backend/app/api/routes/products.py`, `backend/app/api/routes/categories.py`, `backend/app/api/routes/reviews.py`
- Test: `backend/tests/integration/test_admin.py`

**Interfaces:**
- `GET /api/admin/dashboard` -> counts: products, low-stock (`<5`), orders by status, revenue sum.
- `GET /api/admin/orders?status=&page=` -> all orders with customer email.
- `PATCH /api/admin/orders/{id} {status}` -> allowed transitions only (`pending→paid|processing|cancelled`, `paid→processing|shipped|cancelled`, `processing→shipped|cancelled`, `shipped→delivered`, `delivered→{}`, `cancelled→{}`); invalid 409.
- Admin `POST/PUT/DELETE /api/products`, `POST/PUT/DELETE /api/categories`, `PATCH /api/admin/products/{id}/inventory {quantity}`.
- Delete product referenced by order items -> 409; otherwise soft-disable? Spec says delete: hard delete allowed only when unreferenced, else 409 with message.
- All admin routes 401 anonymous / 403 customer.

- [ ] **Step 1: Write failing tests** (RBAC matrix, CRUD, transition matrix, delete restriction, inventory).
- [ ] **Step 2: Run and verify failure.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Verify.**
- [ ] **Step 5: Commit.**

### Task 16: Admin frontend

**Files:**
- Replace: `frontend/src/pages/admin/{Dashboard,Products,ProductForm,Orders,Categories}.tsx`
- Create: `frontend/src/components/AdminRoute.tsx`
- Test: `frontend/src/tests/admin.test.tsx`

**Interfaces:**
- `AdminRoute` requires `user.role === "admin"`, else redirects to `/`.
- Dashboard cards show live counts; products table supports create/edit/delete and inventory update; orders table supports status transitions; categories CRUD.
- Error banners show server `detail`; no fake data.

- [ ] **Step 1: Write failing tests** (customer redirected; admin sees dashboard; create product posts payload).
- [ ] **Step 2: Run and verify failure.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Verify.**
- [ ] **Step 5: Commit.**

---

## Phase 5 — Security Controls and Labs

### Task 17: Security middleware and reusable validation

**Files:**
- Create: `backend/app/middleware/security_headers.py`, `backend/app/middleware/access_log.py`, `backend/app/core/proxy.py`
- Create: `backend/app/services/upload_validation.py`
- Modify: `backend/app/main.py`
- Test: `backend/tests/integration/test_security_headers.py`, `backend/tests/unit/test_validation.py`

**Interfaces:**
- Headers on every response: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Permissions-Policy: camera=(), microphone=(), geolocation=()`, `Content-Security-Policy: default-src 'none'` for API JSON, `Strict-Transport-Security` when HTTPS.
- `client_ip(request: Request) -> str` honors `X-Forwarded-For` only when `trust_proxy_headers` is true; takes the first untrusted hop deterministically; never trusts arbitrary chains blindly (document the App Gateway assumption).
- `validate_upload(filename: str, content: bytes, max_bytes: int) -> str` allows `.png`, `.jpg`, `.jpeg`, `.pdf`; rejects traversal names, empty files, oversized files, and magic-byte mismatch.
- `safe_fixture_path(root: Path, name: str) -> Path` rejects absolute paths, `..`, and resolves inside `root`.

- [ ] **Step 1: Write failing tests** (headers; XFF ignored by default; upload allow/deny matrix; path traversal).
- [ ] **Step 2: Run and verify failure.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Verify.**
- [ ] **Step 5: Commit.**

### Task 18: Security lab backend (safe fixtures)

**Files:**
- Create: `backend/app/services/lab_service.py`, `backend/app/schemas/lab.py`
- Create: `backend/app/api/routes/security_lab.py`
- Create: `backend/tests/fixtures/lab_files/README.txt`
- Test: `backend/tests/integration/test_security_lab.py`

**Interfaces (all under `/api/security-lab`, 404 unless enabled and env != production):**
- `GET /info` -> fixture list (names + descriptions, no findings).
- `GET /sqli?q=` -> parameterized `ILIKE` query; returns `{matches, parameterized: true, input, note}`. Payload `' OR '1'='1` must not return all rows.
- `GET /xss/reflect?q=` -> `{input, encoded}` using `html.escape`; response is JSON, never HTML.
- `POST /xss/notes {content}` / `GET /xss/notes` -> stored in `lab_notes`; returns raw JSON; client renders as text.
- `GET /csrf/token` -> sets `csrf_token` cookie; `POST /csrf/protected` requires matching `X-CSRF-Token` (403 otherwise).
- `GET /idor/items` and `GET /idor/items/{id}` -> only caller's items; other ids 404.
- `GET /bola/orders/{id}` -> only caller's order; other ids 404.
- `POST /jwt/inspect {token}` -> valid claims or `{"valid": false}`; tampered/expired rejected.
- `POST /rate-limit/ping` -> limited to 5/minute; returns 429 when exceeded.
- `POST /upload` (multipart) -> validates with Task 17 helper, returns metadata, discards bytes.
- `GET /files?name=` -> reads only from fixtures dir via `safe_fixture_path`, max 10 KB.
- `GET /cors` -> configured allowlist + request origin (informational).
- `GET /headers` -> the enforced header set (informational).
- `POST /validate` -> Pydantic-validated demo (`email`, `quantity 1..10`, `username` regex, `url` http/https) -> 422 on invalid.

- [ ] **Step 1: Write failing tests** (prod/disabled 404; SQLi no bypass; XSS escaped; CSRF; IDOR/BOLA 404; JWT tamper; upload/path deny; rate limit).
- [ ] **Step 2: Run and verify failure.**
- [ ] **Step 3: Implement with a shared `require_lab_enabled` dependency.**
- [ ] **Step 4: Verify.**
- [ ] **Step 5: Commit.**

### Task 19: WAF lab backend (isolated, safe)

**Files:**
- Create: `backend/app/api/routes/waf_lab.py`
- Test: `backend/tests/integration/test_waf_lab.py`

**Interfaces (all under `/api/waf-lab`, 404 unless `ENABLE_WAF_LAB` and env != production):**
- `GET /rules` -> canned test cases: category (`sqli`, `xss`, `protocol`, `body`, `custom`, `rate`), safe payload string, expected WAF behaviour description. Clearly marked as cases, not results.
- `POST /payload {category, value}` -> validates category allowlist and `len(value) <= 512`; returns escaped echo `{category, value_escaped, executed: false, client_ip, request_id}`. Never evaluates input.
- `GET/POST /echo` -> method/path/query/body-length/selected headers (no cookies/auth)/client_ip, all escaped and truncated.
- `POST /rate-limit` -> 5/minute.
- Custom-rule test: client sends `X-TROVEXA-Block: true`; backend returns normal JSON (WAF is expected to block it when the custom rule is deployed).
- No outbound HTTP calls anywhere.

- [ ] **Step 1: Write failing tests** (disabled 404; escaping; allowlist 422; no outbound call monkeypatch; truncation).
- [ ] **Step 2: Run and verify failure.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Verify.**
- [ ] **Step 5: Commit.**

### Task 20: Security Lab frontend

**Files:**
- Replace: `frontend/src/pages/SecurityLab.tsx`
- Create: `frontend/src/components/lab/{LabCard,ResponseViewer,WafLabPanel,SecurityLabPanel}.tsx`
- Test: `frontend/src/tests/security-lab.test.tsx`

**Interfaces:**
- Two tabs: Application Lab and WAF Lab.
- Each fixture card has a canned safe input, a Run button, and a `ResponseViewer` showing the actual status + JSON.
- WAF tab lists the canned cases and lets the user send `X-TROVEXA-Block: true`; shows the real response or a network error.
- Page shows a banner: "Safe fixtures. No payloads are executed. Results are actual responses."
- If the API returns 404 (disabled), show a clear "disabled in this environment" state.

- [ ] **Step 1: Write failing tests** (renders banner; Run calls API and displays response; disabled state).
- [ ] **Step 2: Run and verify failure.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Verify.**
- [ ] **Step 5: Commit.**

---

## Phase 6 — Docker and Local Integration

### Task 21: Container images and Compose stack

**Files:**
- Create: `backend/Dockerfile`, `backend/.dockerignore`
- Create: `frontend/Dockerfile`, `frontend/nginx.conf`, `frontend/.dockerignore`
- Create: `docker-compose.yml`, `.env.example`, `scripts/smoke.ps1`
- Test: `scripts/smoke.ps1` (HTTP smoke), existing integration suite

**Interfaces:**
- Backend image: `python:3.13-slim`, non-root user, `uvicorn app.main:app --host 0.0.0.0 --port 8000`, entrypoint runs `alembic upgrade head` then starts (compose override).
- Frontend image: `node:22-alpine` build → `nginx:alpine`; nginx serves SPA fallback and proxies `/api` and `/health`/`/ready` to `backend:8000`; adds security headers.
- Compose services: `db` (postgres:16-alpine, healthcheck), `backend`, `frontend`; named volume; `.env` values; no secrets hardcoded.

- [ ] **Step 1: Write the smoke script**

`scripts/smoke.ps1` waits for `http://localhost:3000/health` and `/ready`, asserts both 200, prints status.

- [ ] **Step 2: Build images**

Run: `docker compose build`
Expected: both images build.

- [ ] **Step 3: Start stack and smoke**

Run: `docker compose up -d; ./scripts/smoke.ps1; docker compose ps`
Expected: smoke passes; all services running/healthy.

- [ ] **Step 4: Run integration suite against compose Postgres**

Run: `cd backend; $env:TEST_DATABASE_URL="postgresql+psycopg://trovexa:trovexa@localhost:5432/trovexa_test"; pytest tests -v`
Expected: PASS.

- [ ] **Step 5: Tear down and commit**

```bash
docker compose down -v
git add backend/Dockerfile backend/.dockerignore frontend/Dockerfile frontend/nginx.conf frontend/.dockerignore docker-compose.yml .env.example scripts
git commit -m "feat(docker): multi-stage images and local compose stack"
```

---

## Phase 7 — DevSecOps Pipeline

### Task 22: CI workflow with security gates

**Files:**
- Create: `.github/workflows/ci.yml`

**Interfaces:**
- Triggers: `pull_request`, `push` to `main`.
- Jobs: `frontend` (npm ci, lint, typecheck, vitest, build), `backend` (pip install, ruff, pytest with `postgres:16` service, coverage), `security` (Semgrep, Gitleaks, npm audit `--audit-level=high`, pip-audit, Trivy fs `--exit-code 1 --severity CRITICAL,HIGH`), `terraform` (fmt -check, init -backend=false, validate per env, TFLint, Checkov `--soft-fail=false` for HIGH/CRITICAL).
- Permissions: `contents: read`; no Azure creds in PR jobs.

- [ ] **Step 1: Write workflow.**
- [ ] **Step 2: Validate YAML locally**

Run: `python -c "import yaml,sys; yaml.safe_load(open('.github/workflows/ci.yml'))"`
Expected: no error (install PyYAML if needed).

- [ ] **Step 3: Review every `run:` for secret usage**

Expected: no `echo ${{ secrets... }}`; no credentials in logs.

- [ ] **Step 4: Commit.**

### Task 23: CD workflow with Azure OIDC

**Files:**
- Create: `.github/workflows/cd.yml`

**Interfaces:**
- Triggers: push to `main` (paths) and `workflow_dispatch`.
- `build-and-push` job: `azure/login` with OIDC (`id-token: write`), `az acr build` or docker login + push to ACR, image tag `${{ github.sha }}`.
- `deploy-staging` job: environment `staging`, `terraform apply -auto-approve` using remote state (config from secrets/vars), then `az webapp restart` or deployment slot swap.
- Required secrets/vars documented in README; never printed. Use `Azure/login` `client-id`, `tenant-id`, `subscription-id` from secrets. `ARM_USE_OIDC=true`.

- [ ] **Step 1: Write workflow.**
- [ ] **Step 2: Validate YAML and secret hygiene.**
- [ ] **Step 3: Commit.**

### Task 24: Pipeline documentation

**Files:**
- Create: `docs/devsecops.md`
- Modify: `README.md`

**Interfaces:** lists each gate, what fails the build, how to run locally, required GitHub secrets/vars, OIDC setup steps.

- [ ] **Step 1: Write docs.** Verify commands quoted exist in package/pyproject.
- [ ] **Step 2: Commit.**

---

## Phase 8 — Terraform Azure Infrastructure

> Local verification only. `terraform apply` is not run.

### Task 25: Terraform foundation modules

**Files:**
- Create: `infra/terraform/modules/resource-group/{main,variables,outputs}.tf`
- Create: `infra/terraform/modules/network/{main,variables,outputs}.tf`
- Create: `infra/terraform/modules/log-analytics/{main,variables,outputs}.tf`
- Create: `infra/terraform/modules/key-vault/{main,variables,outputs}.tf`

**Interfaces:**
- Network: VNet CIDR var; subnets `appgw` (/24), `app` (/24, delegation `Microsoft.Web/serverFarms`), `db` (/24, delegation `Microsoft.DBforPostgreSQL/flexibleServers`); NSG per subnet; outputs subnet IDs.
- Key Vault: RBAC authorization, purge protection, soft delete, private endpoint optional; outputs vault URI/id.
- Log Analytics: workspace with retention var; output workspace id.
- Resource Group: name/location/tags; output name.

- [ ] **Step 1: Write modules with variables and outputs.** No hardcoded names beyond defaults.
- [ ] **Step 2: `terraform fmt -recursive` and `terraform init -backend=false; terraform validate` per module.**
- [ ] **Step 3: Commit.**

### Task 26: PostgreSQL module

**Files:**
- Create: `infra/terraform/modules/postgres/{main,variables,outputs}.tf`

**Interfaces:**
- Flexible Server: version 16, private access via delegated subnet + private DNS zone, `public_network_access_enabled = false`, `ssl_enforcement_enabled = true`, storage/sku vars, backup retention var.
- Admin password from `random_password` stored in Key Vault via `azurerm_key_vault_secret`.
- Outputs DB FQDN, database name, secret id.

- [ ] **Step 1-2: Implement, fmt, validate.**
- [ ] **Step 3: Commit.**

### Task 27: ACR and App Service module

**Files:**
- Create: `infra/terraform/modules/app-service/{main,variables,outputs}.tf`

**Interfaces:**
- ACR (Basic/Standard var), admin disabled.
- Linux App Service Plan + App Service container, system-assigned identity.
- VNet integration to `app` subnet; `ip_restriction` allows only App Gateway public IP (var) + optional admin CIDR; SCM separate restriction.
- App settings: `ENVIRONMENT`, `DATABASE_URL` from Key Vault reference, `JWT_SECRET` Key Vault reference, `ENABLE_SECURITY_LAB=false`, `ENABLE_WAF_LAB=false`, `TRUST_PROXY_HEADERS=true`, `APPLICATIONINSIGHTS_CONNECTION_STRING`.
- Key Vault access policy/RBAC role assignment for the identity.
- `health_check_path = "/health"`; `https_only = true`; min TLS 1.2.
- Outputs default hostname, principal id.

- [ ] **Step 1-2: Implement, fmt, validate.**
- [ ] **Step 3: Commit.**

### Task 28: Application Gateway WAF_v2 module

**Files:**
- Create: `infra/terraform/modules/app-gateway/{main,variables,outputs}.tf`

**Interfaces:**
- Public IP (static), WAF_v2 SKU, autoscale min/max var.
- WAF policy: `OWASP` 3.2 (or 4.0 var), `enabled = true`, `mode = var.waf_mode` (`Detection`|`Prevention`), request body inspection, file upload limit, managed rules; custom rule to block header `X-TROVEXA-Block: true`; rate-limit rule on `/api/auth/login` (10/min per IP); optional bot manager.
- Frontend config: HTTP :80 listener (lab) + optional HTTPS :443 listener with Key Vault cert; TLS policy min 1.2.
- Backend pool targets App Service hostname; backend settings HTTPS 443, `pick_host_name_from_backend_address = true`, cookie affinity off, request timeout 30s, probe `/health` interval 30s.
- Routing rule HTTP→backend; HTTPS→backend when enabled.
- Rewrite rule sets `X-Request-ID` to `{var_client_ip}-{var_time_stamp}` for correlation.
- Diagnostics to Log Analytics (WAF + access logs).
- Outputs public IP, WAF policy id.

- [ ] **Step 1-2: Implement, fmt, validate.**
- [ ] **Step 3: Commit.**

### Task 29: Diagnostics module and environments

**Files:**
- Create: `infra/terraform/modules/diagnostics/{main,variables,outputs}.tf`
- Create: `infra/terraform/environments/dev/{main,providers,backend.tf.example,terraform.tfvars.example,variables}.tf`
- Create: `infra/terraform/environments/staging/...` (same shape)
- Create: `infra/terraform/versions.tf` (provider constraints)

**Interfaces:**
- Env composes modules; variables for subscription-agnostic resource names, location, CIDRs, SKUs, `waf_mode`, `enable_https`, `certificate_key_vault_secret_id`, `admin_cidr`.
- Backend config example uses `resource_group_name`, `storage_account_name`, `container_name`, `key` placeholders passed via `-backend-config`.
- Diagnostics: App Gateway, App Service, PostgreSQL → Log Analytics; App Insights for app.

- [ ] **Step 1-2: Implement, fmt.**
- [ ] **Step 3: Validate dev/staging**

Run: `terraform -chdir=infra/terraform/environments/dev init -backend=false; terraform -chdir=... validate`
Expected: success for both.

- [ ] **Step 4: TFLint + Checkov**

Run: `tflint --chdir=...` and `checkov -d infra/terraform` (install if needed).
Expected: no HIGH/CRITICAL; document any accepted findings.

- [ ] **Step 5: Commit.**

---

## Phase 9 — Application Gateway WAF Integration

### Task 30: WAF policy hardening and HTTPS

**Files:**
- Modify: `infra/terraform/modules/app-gateway/*`
- Create: `docs/waf.md`

**Interfaces:**
- Variables `waf_mode`, `waf_rule_set_version` (3.2 default), `enable_https`, `certificate_key_vault_secret_id`, `trusted_admin_cidrs`.
- Custom rules: block `X-TROVEXA-Block: true`; rate-limit login; optional geo/admin path restriction.
- Exclusions only if a documented false positive requires it (none by default).
- `docs/waf.md` explains Detection vs Prevention, request body inspection, rule IDs, how to switch modes, and TLS setup with a custom domain + Key Vault cert.

- [ ] **Step 1: Implement variables/rules.**
- [ ] **Step 2: fmt/validate both envs.**
- [ ] **Step 3: Commit.**

### Task 31: WAF log correlation and KQL

**Files:**
- Create: `docs/kql-queries.md`, `docs/monitoring.md`
- Test: none (documentation), but validate every query against table/column names used by Azure diagnostic settings.

**Interfaces:**
- KQL queries: blocked requests by rule, top source IPs, SQLi/XSS matches, rate-limit hits, detection-vs-prevention counts, join WAF `transactionId` with backend logs by `X-Request-ID` (or documented correlation field), App Service 5xx, PG errors.
- Document diagnostic categories and table names (`AGWFirewallLogs`, `AGWAccessLogs`, `AppServiceHTTPLogs`, `AppServiceConsoleLogs`).

- [ ] **Step 1: Write docs.**
- [ ] **Step 2: Commit.**

---

## Phase 10 — WAF Simulation and Log Verification

### Task 32: Safe local WAF simulation

**Files:**
- Create: `scripts/waf_simulation.py`
- Create: `docs/waf-simulation.md`
- Test: `scripts/waf_simulation.py --self-check`

**Interfaces:**
- Sends canned safe payloads to a configurable base URL:
  - SQLi probe to `/api/waf-lab/payload` (`' OR '1'='1`)
  - XSS probe (`<script>alert(1)</script>`)
  - header/custom-rule probe with `X-TROVEXA-Block: true`
  - body probe `{"note":"<b>safe</b>"}`
  - rate probe loop (max 8 requests, no sustained DoS)
- Asserts each response is JSON and `executed == false`; prints status, request id, and escaped echo. Never prints cookies/tokens.
- `--self-check` runs with a mock transport and asserts payloads are escaped and no outbound non-target requests.
- Clearly states that live WAF blocking results require deployment; locally it verifies backend safety and logging only.

- [ ] **Step 1: Write self-check test (mock HTTP).**
- [ ] **Step 2: Run `python scripts/waf_simulation.py --self-check`.**
- [ ] **Step 3: Run against local compose stack; verify logs contain request IDs and no payload execution.**

- [ ] **Step 4: Commit.**

### Task 33: README, runbook, and final verification

**Files:**
- Replace: `README.md`
- Create: `docs/runbook.md`, `docs/architecture.md`
- Test: full verification commands

**Interfaces:**
- README: prerequisites, local native + Docker setup, env vars, seed accounts (dev only), API summary, test commands, Terraform validation, CI/CD setup, security-lab usage, explicit "what was verified vs not executed".
- Runbook: rotate secrets, switch WAF mode, check logs, migrate/rollback, incident basics.
- Architecture doc: diagrams in text/mermaid, trust boundaries.

- [ ] **Step 1: Write docs.**
- [ ] **Step 2: Run the full verification matrix**

```
backend: ruff check; pytest
frontend: npm run lint; npm run typecheck; npm test -- --run; npm run build
docker: docker compose build; up; smoke; integration tests; down
terraform: fmt -check; validate dev/staging; tflint; checkov
```

- [ ] **Step 3: Record actual results in README "Verification" section; list outstanding issues.**
- [ ] **Step 4: Commit.**

---

## Self-Review Notes

- **Spec coverage:** customer/admin modules, 10 tables, all listed endpoints (+change-password, categories, CSRF, labs), WAF endpoints, pipeline, Terraform modules, monitoring/KQL, UI pages, seed fixtures, Docker, README are each owned by a task.
- **Deferred by design:** payment processing (simulated "paid"), email, product image upload (lab upload only), live Azure apply (requires approval), live WAF results (require deployment). These are documented as non-goals/limits, not silently dropped.
- **Interface consistency:** `get_db`, `get_current_user`, `require_admin`, `client_ip`, `validate_upload`, `safe_fixture_path`, `seed_development_data`, and `/api` base path are defined once and reused.
