# AGENTS.md — Full-Stack Engineering Playbook
## FastAPI (Backend) + React (Frontend)

**Scope:** This document governs every project that uses **FastAPI** for the backend and **React** for the frontend. Treat it as the single source of truth for architecture, workflow, code quality, security, and performance. These instructions take absolute precedence over general workflows.

If a specific repository has stricter local rules, follow the repository-specific rules first and use this file as the baseline.

---

## Working Model

For every non-trivial change, work in this order:

1. **Understand** the requirement.
2. **Write or update** the relevant spec file.
3. **Create a plan** with implementation steps.
4. **Identify risks**, dependencies, and test strategy.
5. **Implement** in small, reviewable commits.
6. **Add or update** unit, integration, and browser tests.
7. **Perform self-review** and security review.
8. **Verify performance** impact.
9. **Open for code review** only after local validation is complete.

Do not begin large implementation work without a written plan and a written spec.

---

## 1. Repository Architecture

We use a **monorepo with clear separation** or **two distinct repositories**. Either way, the boundary is non-negotiable. Treat each repository as independently buildable, testable, and deployable.

```
project-name/
├── backend/                 # FastAPI application
│   ├── app/
│   │   ├── api/
│   │   │   └── v1/
│   │   │       ├── endpoints/
│   │   │       └── deps.py          # Dependencies (DB session, auth)
│   │   ├── core/
│   │   │   ├── config.py            # Pydantic Settings
│   │   │   ├── security.py          # Password hashing, JWT
│   │   │   └── logging.py
│   │   ├── db/
│   │   │   ├── base.py
│   │   │   ├── session.py
│   │   │   └── migrations/
│   │   ├── models/                  # SQLAlchemy models
│   │   ├── schemas/                 # Pydantic schemas
│   │   ├── services/                # Business logic layer
│   │   ├── repositories/            # DB access abstraction
│   │   ├── tasks/                   # Background jobs (Celery / RQ)
│   │   ├── utils/
│   │   └── main.py
│   ├── tests/
│   ├── alembic/             # DB migrations
│   ├── Dockerfile
│   ├── pyproject.toml       # Poetry / pip-tools
│   └── README.md
├── frontend/                # React application
│   ├── src/
│   │   ├── api/                     # Axios / fetch wrappers, generated clients
│   │   ├── assets/
│   │   ├── components/
│   │   │   ├── common/              # Buttons, inputs, modals
│   │   │   └── features/            # Domain-specific components
│   │   ├── hooks/
│   │   ├── pages/
│   │   ├── routes/
│   │   ├── stores/                  # Zustand / Redux / Context
│   │   ├── styles/
│   │   ├── types/
│   │   ├── utils/
│   │   └── main.tsx
│   ├── tests/
│   ├── e2e/                 # Playwright browser tests
│   ├── Dockerfile
│   ├── package.json
│   └── README.md
├── docs/
│   ├── spec/                # Multiple spec.md files (see §2)
│   └── architecture/
├── docker-compose.yml
└── Makefile
```

**Rules:**
- No backend business logic leaks into the frontend.
- No direct DB connections from the frontend.
- Maintain clear API contracts between backend and frontend.
- Avoid tightly coupling frontend implementation details to backend internals.
- Store shared product requirements in specs, not in ad hoc chat history or undocumented assumptions.
- Environment variables are scoped per service (`.env.backend`, `.env.frontend`).

---

## 2. Planning & Specification (`spec.md`)

Before writing code, decompose the feature into **multiple small `spec.md` files** rather than one giant document. This improves parallel work, review velocity, and traceability.

### 2.1 Spec File Granularity
Create one `spec.md` per bounded context or deliverable:

```
docs/spec/
├── 01-auth-flow.md
├── 02-user-profile-api.md
├── 03-dashboard-ui.md
├── 04-notification-service.md
└── 05-deployment-pipeline.md
```

Or by domain:
- `specs/authentication.spec.md`
- `specs/orders-api.spec.md`
- `specs/billing-migration.spec.md`
- `specs/dashboard-ui.spec.md`
- `specs/search-performance.spec.md`

### 2.2 Required Sections in Every `spec.md`
1. **Goal** — One-sentence objective.
2. **Non-Goals** — What is explicitly out of scope.
3. **API Contract** — Endpoints, request/response schemas, status codes.
4. **Data Model** — Entities, relationships, indexes, constraints.
5. **UI/UX Flow** — Wireframes or step-by-step user interactions.
6. **Performance Budget** — Max response time, max bundle size, max DB query count.
7. **Security Considerations** — Authz, input validation, secrets handling.
8. **Test Strategy** — Unit, integration, and E2E coverage targets.
9. **Rollback Plan** — How to revert if the feature fails in production.

Each spec should also contain:
- Title, Status, Owner.
- Background and Problem Statement.
- Functional requirements.
- Technical design.
- Edge cases.
- Rollout notes.

Keep specs focused, small, and easy to review. Update the relevant spec when implementation changes.

### 2.3 Planning Workflow
1. **Discovery** — Write the spec(s) and open a PR into `docs/spec/`.
2. **Review** — At least one backend engineer and one frontend engineer must approve.
3. **Ticket Splitting** — Convert each spec into tracked tasks (GitHub Issues / Jira).
4. **Implementation** — Only start coding after spec approval.

Before coding, produce a short implementation plan that includes:
- Goal and user impact.
- Scope in and scope out.
- Backend changes.
- Frontend changes.
- API contract changes.
- Database or migration changes.
- Performance considerations.
- Security considerations.
- Test plan.
- Rollback or mitigation plan for risky changes.

For medium or large tasks, break work into phases and define acceptance criteria for each phase.

---

## 3. Git Branching Strategy

We follow a **scaled-down GitFlow**:

| Branch | Purpose | Protection |
|--------|---------|------------|
| `main` | Production-ready code | Require PR + CI pass + 2 approvals |
| `staging` | Pre-production integration | Require PR + CI pass + 1 approval |
| `feature/<ticket-id>-short-desc` | New features | Merge into `staging` first |
| `bugfix/<ticket-id>-short-desc` | Bug fixes | Merge into `staging` first |
| `hotfix/<ticket-id>-short-desc` | Critical production fixes | Merge into `main` and backport to `staging` |
| `docs/<short-desc>` | Documentation only | 1 approval allowed |

Alternative naming when tickets are not used:
- `feature/<short-description>`
- `fix/<short-description>`
- `chore/<short-description>`
- `refactor/<short-description>`

Examples:
- `feature/user-profile-edit`
- `fix/login-rate-limit`
- `refactor/order-service-split`
- `feat(auth): add OAuth2 login with Google`

**Rules:**
- Do not commit directly to `main` or `master`.
- Keep branches focused on one logical change.
- Rebase or merge frequently to reduce drift.
- Open pull requests early for visibility when work is large.
- Reference spec files in pull request descriptions.

**Commit Message Convention (Conventional Commits):**
```
<type>(<scope>): <subject>

<body>

<footer>
```

Examples:
- `feat(auth): add OAuth2 login with Google`
- `fix(api): resolve race condition in token refresh`
- `test(e2e): add Playwright coverage for checkout flow`
- `refactor: split billing service logic`

**Pre-merge Checklist:**
- [ ] Branch is rebased on the latest target branch.
- [ ] All CI checks pass (lint, type-check, test, security scan).
- [ ] PR description links to the relevant `spec.md`.
- [ ] Code review comments are resolved.
- [ ] No `console.log`, `print()`, or debugger statements left behind.

---

## 4. Backend Standards (FastAPI + Python)

Use professional Python standards for all backend code.

### 4.1 Code Style
- **PEP 8** is mandatory.
- Use **Black** (`line-length = 88`) for formatting.
- Use **isort** for import sorting.
- Use **Ruff** for fast linting.
- Use **mypy** (strict mode) for static typing.
- Prefer clear names over short names.
- Add type hints for public functions, service layers, and complex internal logic.
- Keep routes thin and move business logic into services.
- Use dependency injection cleanly and consistently.
- Write docstrings where they improve maintainability.
- Keep configuration in environment-driven settings, not hardcoded values.

**Tooling Stack:**
```toml
[tool.black]
line-length = 88

[tool.mypy]
strict = true
warn_return_any = true
warn_unused_ignores = true
```

### 4.2 Architecture Guidance
- API routes handle HTTP concerns only.
- Services handle business rules.
- Repositories or data-access layers handle persistence when complexity justifies them.
- Background tasks and async jobs should be isolated from request/response paths.
- Keep database session management explicit and safe.
- Validate all incoming data with Pydantic models.
- Sanitize and normalize data where needed before storage or downstream use.
- Return consistent error shapes.
- Avoid overly large route handlers, service classes, or modules.

### 4.3 Performance Rules
1. **Avoid N+1 Queries**
   - Always use `selectinload`, `joinedload`, or `raise` in SQLAlchemy relationships.
   - Use pagination (`LIMIT` / `OFFSET` or cursor-based) on every list endpoint.
   - Log slow queries in development; target < 100 ms p95.

2. **Database Indexing**
   - Every foreign key must have an index.
   - Add composite indexes for frequent query patterns (e.g., `user_id + created_at`).
   - Document every custom index in the migration file with a `-- reason:` comment.

3. **Caching**
   - Use **Redis** for:
     - Rate-limiting counters.
     - Session / token blacklists.
     - Expensive computed data (TTL 60 s – 24 h).
   - Cache at the **service layer**, not inside raw SQLAlchemy models.
   - Implement cache invalidation on write (write-through or explicit invalidation).
   - Define cache invalidation rules before adding cache.

4. **Async by Default**
   - Use `async` SQLAlchemy + `asyncpg` for I/O-bound endpoints.
   - Offload CPU-bound work to a background task queue (Celery / RQ / arq).
   - Utilize `async/await` for all I/O bound operations (DB, external APIs).

### 4.4 Data Sanitization & Validation
- **Never trust the client.** Validate every input with **Pydantic** v2.
- Sanitize strings that may be rendered in HTML (e.g., user-generated content) using `bleach` or equivalent.
- Use strict enum validation instead of free strings where possible.
- Reject unexpected fields (`extra = "forbid"` in Pydantic config).

### 4.5 Security Checklist
- [ ] **Authentication:** OAuth2 / JWT via `fastapi-users` or custom secure implementation.
- [ ] **Authorization:** Role-based access control (RBAC) enforced at the endpoint and service layers.
- [ ] **Secrets:** No secrets in code. Use `.env` files + a secrets manager (Vault, AWS SM, etc.).
- [ ] **CORS:** Whitelist exact origins; never use `*` in production.
- [ ] **HTTPS:** Enforce TLS 1.2+; HSTS headers enabled.
- [ ] **Rate Limiting:** Apply per-user and per-IP limits on auth and mutation endpoints.
- [ ] **Dependency Scanning:** Run `safety` or `pip-audit` in CI.
- [ ] **SQL Injection:** Use ORM query builders exclusively; no raw SQL concatenation.
- [ ] **XSS / CSRF:** CSRF tokens for cookie-based sessions; CSP headers in frontend.
- [ ] Hash passwords with approved algorithms.
- [ ] Never store plain-text secrets.
- [ ] Protect admin or privileged routes explicitly.
- [ ] Validate uploaded file types, size, and storage handling.
- [ ] Use secure defaults in configuration.

---

## 5. Frontend Standards (React + TypeScript)

Use React best practices and modern JavaScript standards.

### 5.1 Code Style
- **Airbnb JavaScript Style Guide** (adapted for TypeScript) is the baseline.
- Use **ESLint** with `eslint-config-airbnb`, `eslint-plugin-react-hooks`, and `@typescript-eslint`.
- Use **Prettier** for formatting.
- Use **TypeScript** in strict mode (`strict: true`).
- Prefer functional components and hooks.
- Keep components small and focused.
- Separate presentational logic from data-fetching logic when complexity grows.
- Centralize API calls in a client or service layer.
- Use consistent folder and naming conventions.

**Tooling Stack:**
```json
{
  "eslintConfig": {
    "extends": [
      "airbnb",
      "airbnb/hooks",
      "plugin:@typescript-eslint/recommended",
      "plugin:react/recommended",
      "prettier"
    ]
  },
  "prettier": {
    "semi": true,
    "singleQuote": true,
    "trailingComma": "es5"
  }
}
```

### 5.2 Quality Requirements
- Support responsive behavior where relevant.
- Avoid hardcoded secrets, endpoints, or environment-specific values.
- Handle API failures gracefully.
- Keep forms validated on both client and server.
- Do not trust frontend validation alone.
- Validate and handle loading, empty, error, and success states.
- Avoid unnecessary re-renders.
- Prefer accessible, semantic HTML.
- Keep state local unless it truly needs to be shared.

### 5.3 Performance Rules
1. **Bundle Size**
   - Lazy-load routes with `React.lazy()` + `Suspense`.
   - Analyze bundle size with `vite-bundle-visualizer` or `webpack-bundle-analyzer`.
   - Keep initial JS < 200 KB gzipped.
   - Implement Code Splitting using `React.lazy` and dynamic imports for route-level components.

2. **Rendering**
   - Memoize expensive computations (`useMemo`).
   - Memoize callback references (`useCallback`) when passed to optimized child components.
   - Use `React.memo` for pure presentational components that receive stable props.
   - Use `useTransition` for non-urgent updates and `Suspense` for data fetching.

3. **Data Fetching**
   - Use **TanStack Query (React Query)** or **SWR** for server-state caching.
   - Stale-while-revalidate by default; set reasonable `staleTime` and `cacheTime`.
   - Debounce search inputs (≥ 300 ms) to avoid request storms.
   - Debounce or batch frontend requests where appropriate.

4. **Asset Optimization**
   - Serve images in WebP/AVIF with fallbacks.
   - Use responsive `srcSet` for images.
   - Preload critical fonts; subset font files.

### 5.4 Data Sanitization & Validation
- Validate all API responses with **Zod** or **io-ts** before they enter the UI state.
- Sanitize HTML rendered from user content with `DOMPurify`.
- Never store sensitive tokens in `localStorage`; use `httpOnly` cookies where possible.

### 5.5 Security Checklist
- [ ] **Dependency Scanning:** Run `npm audit` / `pnpm audit` in CI; fail on high/critical.
- [ ] **XSS Prevention:** Escape output; sanitize DOM insertion.
- [ ] **CSP:** Configure Content-Security-Policy headers.
- [ ] **Secrets:** No API keys or secrets in the client bundle.
- [ ] **Auth Redirects:** Validate redirect URLs; prevent open redirects.
- [ ] Do not trust client state for authorization.
- [ ] Avoid dangerous HTML rendering unless strictly necessary and sanitized.
- [ ] Handle tokens securely according to the project auth model.
- [ ] Prevent accidental exposure of secrets in bundles.

---

## 6. Data Validation and Sanitization

Always validate and sanitize data at system boundaries.

- Validate request payloads.
- Validate query parameters and path parameters.
- Validate form inputs on the frontend for usability.
- Re-validate on the backend for correctness and security.
- Sanitize strings when needed to prevent unsafe rendering or persistence issues.
- Normalize formats such as email, phone, and identifiers where applicable.
- Reject malformed or unexpected input early.

Do not assume internal callers always send valid data.

---

## 7. Performance Instructions

Performance is a default requirement, not an optional improvement.

### Measurable Targets
- Target **< 100 ms p95** for API responses.
- Keep initial frontend JS **< 200 KB gzipped**.
- Target **≥ 80 %** code coverage; fail CI if < 80 %.
- Retry flaky E2E tests up to 2 times in CI; investigate and fix flakes, do not ignore them.

### Design & Review Checklist
When designing or reviewing changes, check for:
- N+1 queries.
- Missing database indexes.
- Repeated expensive queries.
- Excessive network requests.
- Large payloads.
- Unbounded pagination or list endpoints.
- Blocking operations inside request paths.
- Repeated rendering or unnecessary React state updates.
- Slow initial page loads.
- Inefficient serialization or deserialization.

### Required Practices
- Avoid N+1 queries by using proper joins, eager loading, batching, or aggregation.
- Add database indexes for frequently filtered, sorted, joined, or unique columns.
- Use caching when repeated reads are expensive and consistency rules allow it.
- Cache at the correct layer: database query, application service, API response, CDN, or browser.
- Use pagination for large collections.
- Select only the fields actually needed.
- Avoid loading full related objects when only counts or summaries are required.
- Profile or measure before and after major performance changes.
- Prefer async-safe and non-blocking patterns in FastAPI paths.

### Database Work
- Review query plans for expensive queries.
- Ensure migrations include necessary indexes.
- Avoid full table scans on hot paths when better options exist.
- Be careful with ORM patterns that hide costly query behavior.

---

## 8. Security Instructions

Every change must receive a basic security review.

### Minimum Security Checks
- Validate and sanitize inputs.
- Enforce authentication and authorization correctly.
- Apply least privilege principles.
- Protect secrets and tokens.
- Avoid exposing internal errors to clients.
- Use parameterized queries or ORM-safe patterns.
- Check for injection risks.
- Check for insecure direct object references.
- Check for broken access control.
- Check for unsafe file handling.
- Check for SSRF, XSS, CSRF, and open redirect risks when relevant.
- Confirm CORS settings are intentional.
- Confirm rate limiting for abuse-prone endpoints where appropriate.
- Confirm logging does not leak secrets or sensitive personal data.
- Protect against SQL Injection (use ORM), XSS (React's auto-escaping + sanitization), and CSRF.

---

## 9. Database Instructions

Database changes must be deliberate and reviewable.

- Write migrations for schema changes.
- Make migrations reversible when possible.
- Add indexes intentionally and explain why.
- Define constraints for correctness, not only application-side checks.
- Avoid schema changes without backfill or compatibility planning when production data exists.
- Consider data volume and migration runtime.
- Review locking and rollout risk for large tables.
- Every foreign key and frequently filtered column (e.g., `email`, `slug`, `created_at`) must have a database index.

---

## 10. API Design Instructions

API changes should be predictable and well documented.

- Keep request and response shapes consistent.
- Version APIs when change risk justifies it.
- Avoid breaking changes without migration planning.
- Use explicit status codes.
- Return actionable error messages without leaking internals.
- Document new endpoints and contract changes in a spec.
- Keep API naming consistent across resources.
- Communication: RESTful API with JSON exchange; strictly typed with Pydantic (Backend) and TypeScript/Zod (Frontend).

---

## 11. Testing Strategy

Every meaningful code change should include tests or a documented reason why tests were not added.

### 11.1 Backend Testing

**Framework:** `pytest` + `pytest-asyncio` + `httpx` (for async FastAPI).

**Test Pyramid:**
- **Unit Tests (70%)** — Services, utilities, pure functions.
- **Integration Tests (25%)** — API endpoints with an in-memory or test-container DB.
- **Contract Tests (5%)** — Validate API schemas against frontend expectations.

**Rules:**
- Follow PEP 8 for test code as well.
- Use `factory_boy` or custom factories for test data.
- Run DB tests inside **Testcontainers** (PostgreSQL) or with `pytest-postgresql`.
- Mock external HTTP calls with `respx` or `aioresponses`.
- Target ≥ 80 % code coverage; fail CI if < 80 %.
- Name tests descriptively: `test_should_raise_404_when_user_not_found`.
- Test success paths.
- Test validation failures.
- Test authorization failures.
- Test edge cases.
- Test database behavior for critical queries and constraints.
- Test concurrency-sensitive logic when relevant.

### 11.2 Frontend Testing

**Framework:** `Vitest` (or `Jest`) + `React Testing Library`.

**Test Pyramid:**
- **Unit Tests (60%)** — Hooks, utilities, reducers.
- **Component Tests (30%)** — Render + user interaction in isolation.
- **Integration Tests (10%)** — Multi-component flows with MSW (Mock Service Worker).

**Rules:**
- Prefer `screen` queries over `container` queries.
- Avoid testing implementation details; test behavior from the user's perspective.
- Mock API layers, not internal React state.
- Test rendering states.
- Test user interactions.
- Test error handling.
- Test form validation behavior.
- Test accessibility-sensitive behavior where relevant.

### 11.3 End-to-End Browser Testing (Playwright)

**Framework:** [Playwright](https://playwright.dev/)

**Location:** `frontend/e2e/` (or a dedicated `e2e/` repo if backend/frontend are fully split).

**Required Coverage:**
- Critical user journeys (login, checkout, core workflows).
- Cross-browser smoke tests (Chromium, Firefox, WebKit).
- Mobile viewport regressions.

**Rules:**
- Use the **Page Object Model** to keep selectors maintainable.
- Run E2E tests against a **fully deployed staging environment** or **Docker Compose** stack in CI.
- Seed the DB with deterministic fixtures before each test run.
- Parallelize tests with `fullyParallel: true` where possible.
- Retry flaky tests up to 2 times in CI; investigate and fix flakes, do not ignore them.
- Record traces and videos on first retry for debugging.
- Maintain browser tests for critical paths such as login, signup, checkout, dashboard access, CRUD flows, and major form submissions.
- Prefer stable selectors such as roles, labels, and test ids.
- Avoid brittle selectors tied to layout or styling.
- Keep tests deterministic and isolated.
- Capture screenshots, traces, or videos for failing scenarios when possible.
- Run Playwright in CI for core flows.

**Example Page Object:**
```ts
// e2e/pages/LoginPage.ts
export class LoginPage {
  constructor(private page: Page) {}

  async goto() {
    await this.page.goto('/login');
  }

  async login(email: string, password: string) {
    await this.page.fill('[data-testid="email"]', email);
    await this.page.fill('[data-testid="password"]', password);
    await this.page.click('[data-testid="login-button"]');
  }
}
```

When a bug is fixed, add a test that would have caught it when practical.

---

## 12. Code Review Guidelines

Every pull request must receive **at least one domain-specific approval** (backend PR → backend reviewer; frontend PR → frontend reviewer) and **one cross-functional approval** for API changes.

All pull requests should receive code review before merge.

### 12.1 Review Checklist
Reviewers must check:
- [ ] **Correctness:** Does the code solve the problem described in the spec?
- [ ] **Scope alignment with spec.**
- [ ] **Readability and maintainability.**
- [ ] **Test coverage.**
- [ ] **Security impact:** Are inputs validated? Are secrets handled safely?
- [ ] **Performance impact:** Are there N+1 queries, unmemoized renders, or missing indexes?
- [ ] **Database and migration safety.**
- [ ] **API contract clarity.**
- [ ] **Naming and structure quality.**
- [ ] **Documentation:** Are complex functions, public APIs, and non-obvious logic documented?
- [ ] **Observability:** Are there appropriate logs, metrics, or error tracking?

### 12.2 Review Etiquette
- Be constructive. Suggest code snippets, not just criticisms.
- If a PR is > 400 lines, request it be split.
- Approve only when you would be comfortable deploying the code yourself.

### 12.3 Self-Review Checklist
Authors must self-review before requesting review:
- [ ] The implementation matches the spec.
- [ ] The branch contains no unrelated changes.
- [ ] Tests were added or updated.
- [ ] Linting and formatting were run.
- [ ] Security concerns were considered.
- [ ] Performance concerns were considered.
- [ ] Migrations and indexes were reviewed.
- [ ] Error handling is consistent.
- [ ] Logging is useful and safe.

---

## 13. Definition of Done

Work is done only when:

- A spec exists or has been updated.
- The plan has been completed.
- Code is implemented and reviewed.
- Tests pass at the appropriate levels.
- Security review was performed.
- Performance review was performed.
- Documentation is updated where needed.
- The branch is ready for merge without hidden follow-up work.

---

## 14. Pull Request Expectations

Each pull request should include:

- Summary of the change.
- Link or reference to the relevant spec file or files.
- Risk areas.
- Test evidence.
- Security notes if relevant.
- Performance notes if relevant.
- Migration notes if relevant.

If the change is large, split it into smaller pull requests when possible.

---

## 15. CI/CD Pipeline

A typical pipeline for both services:

```yaml
stages:
  - lint
  - type-check
  - test
  - security-scan
  - build
  - e2e
```

**Backend Jobs:**
1. `black --check .`
2. `ruff check .`
3. `mypy app/`
4. `pytest --cov=app --cov-fail-under=80`
5. `bandit -r app/`
6. `safety check` (or `pip-audit`)
7. `docker build`

**Frontend Jobs:**
1. `eslint . --max-warnings=0`
2. `tsc --noEmit`
3. `vitest run --coverage`
4. `npm audit --audit-level=high`
5. `docker build`
6. `playwright test` (against the full stack)

---

## 16. Observability & Operations

- **Logging:** Structured JSON logs (backend). Use correlation IDs across requests.
- **Metrics:** Expose Prometheus metrics; track p50/p95/p99 latency and error rates.
- **Health Checks:** Provide `/health` (liveness) and `/ready` (readiness) endpoints.
- **Alerting:** Page on 5xx rate > 0.1 % or p95 latency > 500 ms for 5 minutes.

---

## 17. Reusable Delivery Checklist

Before merge, confirm:

- [ ] Specs are present and current.
- [ ] Branch naming follows convention.
- [ ] Backend code follows PEP 8 and FastAPI best practices.
- [ ] Frontend code follows React best practices and linting standards.
- [ ] Data is validated and sanitized.
- [ ] N+1 queries were checked.
- [ ] Required indexes were considered.
- [ ] Caching was considered where appropriate.
- [ ] Security review was completed.
- [ ] Unit, integration, and Playwright tests were updated.
- [ ] Code review feedback was addressed.

---

## 18. Quick Reference

| Concern | Backend | Frontend |
|---------|---------|----------|
| Language | Python 3.11+ | TypeScript 5+ |
| Framework | FastAPI | React 18+ |
| Linter | Ruff + Black | ESLint (Airbnb) + Prettier |
| Type Checker | mypy (strict) | tsc (strict) |
| Testing | pytest | Vitest + React Testing Library |
| E2E | Playwright (shared) | Playwright |
| Caching | Redis | TanStack Query / SWR |
| Auth | OAuth2 / JWT | httpOnly cookies / secure storage |
| DB | PostgreSQL + asyncpg | N/A |
| ORM | SQLAlchemy 2.0 (async) | N/A |

---

## 19. Default Rule

When in doubt, choose the option that improves:

- clarity,
- correctness,
- security,
- performance,
- testability,
- maintainability,
- and reviewability.

If a project needs exceptions, document them in that repository rather than silently ignoring this standard.

---

## 20. Change Log

| Date | Author | Change |
|------|--------|--------|
| YYYY-MM-DD | @you | Initial version |

> **Note:** Update this file whenever tooling, architecture, or team conventions evolve.
