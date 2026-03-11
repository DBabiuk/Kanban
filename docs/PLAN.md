# TaskFlow — Implementation Plan

## Phase Overview

| Phase | Focus | Status |
|---|---|---|
| 1 | Project scaffolding & infrastructure | [x] |
| 2 | Auth — registration, login, JWT | [x] |
| 3 | Workspaces & members (RBAC) | [x] |
| 4 | Boards & Columns | [x] |
| 5 | Cards (full CRUD) | [x] |
| 6 | Drag & Drop + reordering | [x] |
| 7 | WebSockets — real-time sync | [x] |
| 8 | Activity log | [x] |
| 9 | Background tasks — deadline notifications | [x] |
| 10 | Frontend polish — filters, search, themes | [x] |
| 11 | Testing | [x] |
| 12 | Docker & deployment | [x] |

---

## Phase 1 — Project Scaffolding & Infrastructure

**Goal:** Running skeleton with DB connection, migrations, and frontend dev server.

### Backend
- [ ] FastAPI app factory (`app/main.py`)
- [ ] Config via `pydantic-settings` (`.env` support)
- [ ] Async PostgreSQL connection (asyncpg + SQLAlchemy 2.0)
- [ ] Redis connection
- [ ] Alembic setup + initial migration
- [ ] Health check endpoint `GET /health`
- [ ] CORS configuration
- [ ] Base SQLAlchemy model (id, created_at, updated_at)

### Frontend
- [ ] Vite + Vue 3 project init
- [ ] TailwindCSS setup
- [ ] Vue Router setup (placeholder routes)
- [ ] Pinia setup
- [ ] Axios instance with base URL + interceptors
- [ ] Basic layout components (AppShell, Sidebar, Navbar)

### Infra
- [ ] `docker-compose.dev.yml` — postgres, redis, pgadmin
- [ ] `.env.example`
- [ ] `.gitignore`

---

## Phase 2 — Authentication

**Goal:** Secure JWT auth with refresh token rotation.

### Backend
- [ ] `User` model (id, email, full_name, hashed_password, is_active, avatar_url)
- [ ] Password hashing (bcrypt via passlib)
- [ ] JWT access token (15 min) + refresh token (7 days, stored in DB)
- [ ] `POST /api/v1/auth/register`
- [ ] `POST /api/v1/auth/login`
- [ ] `POST /api/v1/auth/refresh`
- [ ] `POST /api/v1/auth/logout`
- [ ] `GET /api/v1/auth/me`
- [ ] `get_current_user` FastAPI dependency
- [ ] RefreshToken model + repository

### Frontend
- [ ] Auth store (Pinia) — user, tokens, login/logout actions
- [ ] Axios interceptor — attach access token, auto-refresh on 401
- [ ] Login page
- [ ] Register page
- [ ] Route guards (redirect to login if unauthenticated)

---

## Phase 3 — Workspaces & Members (RBAC)

**Goal:** Multi-tenant workspace structure with role-based permissions.

### Backend
- [ ] `Workspace` model (id, name, slug, owner_id, created_at)
- [ ] `WorkspaceMember` model (workspace_id, user_id, role: owner/member/viewer)
- [ ] Permission dependency `require_workspace_role(min_role)`
- [ ] `GET /api/v1/workspaces` — list my workspaces
- [ ] `POST /api/v1/workspaces` — create workspace
- [ ] `GET /api/v1/workspaces/{id}` — get workspace detail
- [ ] `PATCH /api/v1/workspaces/{id}` — update (owner only)
- [ ] `DELETE /api/v1/workspaces/{id}` — delete (owner only)
- [ ] `GET /api/v1/workspaces/{id}/members`
- [ ] `POST /api/v1/workspaces/{id}/members` — invite by email
- [ ] `PATCH /api/v1/workspaces/{id}/members/{user_id}` — change role
- [ ] `DELETE /api/v1/workspaces/{id}/members/{user_id}` — remove member

### Frontend
- [ ] Workspace store (Pinia)
- [ ] Workspace list / switcher in sidebar
- [ ] Create workspace modal
- [ ] Workspace settings page (members tab)
- [ ] Invite member form

---

## Phase 4 — Boards & Columns

**Goal:** Board management within a workspace; column CRUD and reordering.

### Backend
- [ ] `Board` model (id, workspace_id, title, description, is_archived)
- [ ] `Column` model (id, board_id, title, order, color)
- [ ] Board CRUD endpoints
- [ ] Column CRUD endpoints
- [ ] `PATCH /api/v1/columns/reorder` — update order for multiple columns atomically

### Frontend
- [ ] Board list page (per workspace)
- [ ] Create / edit board modal
- [ ] Board page layout (horizontal columns)
- [ ] Add column inline
- [ ] Edit / delete column
- [ ] Column reorder (drag handle, no cards yet)

---

## Phase 5 — Cards (Full CRUD)

**Goal:** Cards with all metadata; nested inside columns.

### Backend
- [ ] `Card` model (id, column_id, board_id, title, description, priority, deadline, order, created_by)
- [ ] `Label` model + `CardLabel` association
- [ ] `CardAssignee` association (card_id, user_id)
- [ ] Card CRUD endpoints
- [ ] Card detail endpoint (with labels, assignees)
- [ ] Filter params: priority, assignee, label, deadline_before

### Frontend
- [ ] Card component (compact view in column)
- [ ] Card detail modal / drawer (full edit form)
- [ ] Priority badge, deadline badge, assignee avatars
- [ ] Label management (create label on board, attach to card)
- [ ] Assign member to card
- [ ] Card quick actions (right-click or "..." menu)

---

## Phase 6 — Drag & Drop + Reordering

**Goal:** Smooth drag & drop for cards across columns and for column reordering.

### Frontend
- [ ] Integrate `vue-draggable-plus` (or `@vueuse/gesture`)
- [ ] Card drag within same column (reorder)
- [ ] Card drag between columns (move)
- [ ] Column drag (reorder)
- [ ] **Optimistic UI** — update local state immediately, sync with API in background, rollback on error

### Backend
- [ ] `PATCH /api/v1/cards/reorder` — accepts `{card_id, new_column_id, new_order}`
- [ ] Atomic order update for affected cards

---

## Phase 7 — WebSockets (Real-time Sync)

**Goal:** All connected users on a board see changes instantly.

### Backend
- [ ] `ConnectionManager` — manages active WebSocket connections per board
- [ ] Redis pub/sub as broker (multiple server instances support)
- [ ] `WS /ws/boards/{board_id}` endpoint
- [ ] Broadcast events on: card create/update/move/delete, column create/update/delete/reorder
- [ ] Auth via token query param on WS connection
- [ ] Presence tracking (who is currently viewing the board)

### Frontend
- [ ] `useWebSocket` composable — connect, reconnect on disconnect, message dispatch
- [ ] WebSocket store / event bus — apply incoming events to Pinia stores
- [ ] Show online presence indicators (user avatars on board header)

---

## Phase 8 — Activity Log

**Goal:** Full audit trail of board actions.

### Backend
- [ ] `ActivityLog` model (id, board_id, user_id, action, entity_type, entity_id, payload JSON, created_at)
- [ ] `ActivityService` — write log entries from service layer
- [ ] `GET /api/v1/boards/{id}/activity?limit=50&offset=0`
- [ ] Log entries for: card create, update, move, delete; column create, delete; member added

### Frontend
- [ ] Activity log sidebar panel on board page
- [ ] Formatted activity entries ("John moved Card X to Done", "2 min ago")
- [ ] Load more (pagination)

---

## Phase 9 — Background Tasks (Deadline Notifications)

**Goal:** Email alerts for approaching card deadlines.

### Backend
- [ ] APScheduler setup (runs inside FastAPI process)
- [ ] Scheduled job: every hour, find cards with deadline in next 24h, not yet notified
- [ ] `NotificationLog` model — prevent duplicate sends
- [ ] Email via SMTP (or mock to console in dev)
- [ ] `CardNotified` flag / last_notified_at on card

---

## Phase 10 — Frontend Polish

**Goal:** Filters, search, themes, empty states, loading skeletons.

- [ ] Card search (filter cards on board by keyword)
- [ ] Filter bar: by assignee, label, priority, has deadline
- [ ] Dark / light theme toggle (Tailwind `dark:` classes)
- [ ] Loading skeletons for board, columns, cards
- [ ] Empty states (no boards, no cards)
- [ ] Toast notifications (success / error)
- [ ] Responsive layout (tablet support)

---

## Phase 11 — Testing

### Backend (Pytest)
- [ ] Test database setup (separate test DB, transaction rollback)
- [ ] Auth tests (register, login, token refresh)
- [ ] Workspace / membership tests
- [ ] Board / column / card CRUD tests
- [ ] Permission tests (viewer cannot create cards, etc.)
- [ ] WebSocket tests

### Frontend (Vitest)
- [ ] Auth store tests
- [ ] API mocking with `msw` or `vi.mock`
- [ ] Component tests for Card, Column
- [ ] `useWebSocket` composable tests

---

## Phase 12 — Docker & Deployment

- [ ] `backend/Dockerfile` (multi-stage)
- [ ] `frontend/Dockerfile` (multi-stage, nginx static serve)
- [ ] `nginx/nginx.conf` — reverse proxy to backend, serve frontend
- [ ] `docker-compose.yml` (production)
- [ ] `docker-compose.dev.yml` (development, hot reload)
- [ ] GitHub Actions CI — lint + test on PR
- [ ] Deploy to VPS or Railway/Render (optional)
- [ ] `README.md` screenshots and demo link

---

## Database Schema (Full)

```sql
users              (id, email, full_name, hashed_password, avatar_url, is_active, created_at)
refresh_tokens     (id, user_id, token_hash, expires_at, revoked)

workspaces         (id, name, slug, owner_id, created_at, updated_at)
workspace_members  (workspace_id, user_id, role)

boards             (id, workspace_id, title, description, is_archived, created_at)
columns            (id, board_id, title, color, order, created_at)

cards              (id, column_id, board_id, title, description, priority,
                    deadline, order, created_by, last_notified_at, created_at, updated_at)
labels             (id, board_id, name, color)
card_labels        (card_id, label_id)
card_assignees     (card_id, user_id)

activity_logs      (id, board_id, user_id, action, entity_type, entity_id,
                    payload, created_at)
```

---

## Key Technical Decisions

| Decision | Choice | Reason |
|---|---|---|
| ORM | SQLAlchemy 2.0 async | Modern async support, type safety |
| Migrations | Alembic | Industry standard for SQLAlchemy |
| WebSocket broker | Redis pub/sub | Stateless backend, scalable |
| State management | Pinia | Vue 3 standard, Composition API friendly |
| Drag & drop | vue-draggable-plus | Mature, Vue 3 native |
| Background jobs | APScheduler | Simple, no separate worker process needed |
| Auth storage | Access: memory (Pinia) / Refresh: httpOnly cookie | Security best practice |
