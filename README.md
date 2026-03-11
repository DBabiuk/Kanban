# TaskFlow — Real-time Kanban Board

A full-stack project management application with real-time collaboration, built as a portfolio project.

[![CI](https://github.com/DBabiuk/Kanban/actions/workflows/ci.yml/badge.svg)](https://github.com/DBabiuk/Kanban/actions/workflows/ci.yml)

![Board view](docs/screenshots/screenshot1.png)

<p align="center">
  <img src="docs/screenshots/screenshot2.png" width="49%" />
  <img src="docs/screenshots/screenshot3.png" width="49%" />
</p>

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Vue 3 (Composition API), Pinia, Vue Router, TailwindCSS, Vite |
| Backend | Python 3.12, FastAPI, SQLAlchemy 2.0 (async), Alembic |
| Database | PostgreSQL 16 |
| Cache / PubSub | Redis 7 |
| Real-time | WebSockets + Redis pub/sub |
| Auth | JWT access token (in-memory) + refresh token (httpOnly cookie) |
| Testing | Pytest, pytest-asyncio, Vitest |
| Infra | Docker, Docker Compose, Nginx |

## Features

- **Workspaces** — isolated environments with role-based access (Owner / Member / Viewer)
- **Boards & Columns** — multiple boards per workspace, customizable pipeline stages
- **Cards** — title, description, priority, deadline, labels, assignees
- **Drag & Drop** — reorder cards within and across columns; reorder columns
- **Real-time sync** — all changes broadcast instantly via WebSockets to every connected user
- **Activity log** — full audit trail of board actions
- **Deadline notifications** — background scheduler emails assignees before deadlines
- **Filtering** — filter cards by keyword, priority, label, assignee
- **Dark / light theme**
- **Optimistic UI** — instant local updates, rollback on API error

## Project Structure

```
taskflow/
├── backend/
│   ├── app/
│   │   ├── api/v1/
│   │   │   ├── endpoints/    # auth, workspaces, boards, cards, activity
│   │   │   ├── ws.py         # WebSocket endpoint + ConnectionManager
│   │   │   └── router.py
│   │   ├── core/             # config, security, dependencies, permissions, events
│   │   ├── db/               # async session, base model, redis
│   │   ├── models/           # SQLAlchemy ORM models
│   │   ├── schemas/          # Pydantic request / response schemas
│   │   ├── services/         # business logic layer
│   │   ├── repositories/     # data access layer
│   │   └── tasks/            # APScheduler deadline notifier
│   ├── migrations/           # Alembic migrations
│   ├── scripts/              # seed.py / unseed.py — demo data
│   ├── tests/
│   └── Dockerfile
│
├── frontend/
│   ├── src/
│   │   ├── api/              # Axios instances and API calls
│   │   ├── components/       # reusable UI components
│   │   ├── composables/      # useWebSocket
│   │   ├── layouts/
│   │   ├── pages/            # route-level page components
│   │   ├── router/
│   │   └── stores/           # Pinia stores (auth, kanban, workspace, ui)
│   ├── Dockerfile
│   └── package.json
│
├── nginx/nginx.conf
├── .github/workflows/ci.yml
├── docker-compose.yml        # production stack
├── docker-compose.dev.yml    # development stack (hot reload)
└── .env.example
```

## Data Model

```
User
 └── WorkspaceMember (role) ──▶ Workspace
                                  └── Board
                                        ├── Column (order)
                                        │     └── Card (order)
                                        │           ├── CardLabel
                                        │           └── CardAssignee
                                        ├── Label
                                        └── ActivityLog
```

## Getting Started

### Quick Start — Production stack

Runs the full application behind Nginx on port 80.

```bash
git clone https://github.com/DBabiuk/Kanban.git
cd Kanban
cp .env.example .env          # review and edit values
docker compose up --build -d
```

| URL | Description |
|---|---|
| `http://localhost` | Application |

> Nginx only proxies `/api/` and `/ws/` — FastAPI's `/docs` are not exposed in the
> production stack. Use the dev stack below to access interactive API docs.

### Development Stack — hot reload

Runs backend with `--reload` and frontend with Vite dev server. All services in Docker.

```bash
docker compose -f docker-compose.dev.yml up --build
```

| URL | Description |
|---|---|
| `http://localhost:5173` | Frontend (Vite HMR) |
| `http://localhost:8000/docs` | FastAPI interactive docs |
| `http://localhost:5050` | pgAdmin (`admin@taskflow.app` / `admin`) |
| `http://localhost:8025` | MailHog — catch outgoing emails |

### Local Development (no Docker for app)

Use the dev compose to start only the infrastructure:

```bash
docker compose -f docker-compose.dev.yml up postgres redis mailhog -d
```

**Backend:**
```bash
cd backend
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example ../.env    # if not done yet
alembic upgrade head
uvicorn app.main:app --reload
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

### Demo Data

Once the stack is running, populate the board with realistic sample data:

```bash
# Create demo workspace, board, columns, cards and 3 users
docker compose exec backend python scripts/seed.py

# Remove all seed data (real user data is never touched)
docker compose exec backend python scripts/unseed.py
```

Demo accounts (password: `demo1234`):
- `demo@seed.taskflow` — workspace owner
- `alice@seed.taskflow`
- `bob@seed.taskflow`

## API Reference

All endpoints are prefixed with `/api/v1`. Interactive docs available at `/docs` (FastAPI Swagger UI).

```
# Auth
POST   /auth/register
POST   /auth/login
POST   /auth/refresh
POST   /auth/logout
GET    /auth/me

# Workspaces
GET    /workspaces
POST   /workspaces
GET    /workspaces/{id}
PATCH  /workspaces/{id}
DELETE /workspaces/{id}

# Workspace members
GET    /workspaces/{id}/members
POST   /workspaces/{id}/members
PATCH  /workspaces/{id}/members/{user_id}
DELETE /workspaces/{id}/members/{user_id}

# Boards
GET    /workspaces/{workspace_id}/boards
POST   /workspaces/{workspace_id}/boards
GET    /boards/{id}
PATCH  /boards/{id}
DELETE /boards/{id}

# Columns
POST   /boards/{board_id}/columns
PATCH  /boards/{board_id}/columns/reorder
PATCH  /columns/{id}
DELETE /columns/{id}

# Cards
POST   /columns/{column_id}/cards
GET    /cards/{id}
PATCH  /cards/{id}
DELETE /cards/{id}
PATCH  /boards/{board_id}/cards/reorder

# Labels
GET    /boards/{board_id}/labels
POST   /boards/{board_id}/labels
DELETE /labels/{id}

# Card labels & assignees
POST   /cards/{id}/labels/{label_id}
DELETE /cards/{id}/labels/{label_id}
POST   /cards/{id}/assignees/{user_id}
DELETE /cards/{id}/assignees/{user_id}

# Activity
GET    /boards/{board_id}/activity

# WebSocket
WS     /ws/boards/{board_id}?token=<access_token>

# Health
GET    /health
```

## Architecture Notes

- **3-layer backend**: Router → Service → Repository
- **WebSocket broker**: Redis pub/sub decouples connection management from broadcast logic — multiple backend instances can run without shared in-process state
- **Single backend worker in production**: APScheduler and the Redis subscriber run in the FastAPI process; multiple workers would duplicate them. Scale by adding a separate worker process or switching to Celery
- **Auth**: Access token stored in Pinia (memory only, cleared on tab close); refresh token in httpOnly cookie to mitigate XSS

## License

MIT
