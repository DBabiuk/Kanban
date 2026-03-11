# TaskFlow — Architecture Overview

## Request Flow

```
Browser
  │
  ├── HTTP  ──> Nginx ──> FastAPI (uvicorn)
  │                           │
  │                           ├── Dependency Injection (auth, db session)
  │                           ├── Router (api/v1/...)
  │                           ├── Service Layer (business logic)
  │                           ├── Repository Layer (DB queries)
  │                           └── PostgreSQL
  │
  └── WS   ──> Nginx ──> FastAPI WebSocket
                              │
                              ├── ConnectionManager (in-memory per instance)
                              └── Redis Pub/Sub (cross-instance broadcast)
```

## Backend Layers

```
API Layer (routers)         — HTTP validation, auth, call service
    │
Service Layer               — Business logic, orchestration, activity logging
    │
Repository Layer            — All DB queries, no business logic
    │
Database (SQLAlchemy)       — Async sessions, models
```

This separation means:
- **Routers** never touch the DB directly
- **Services** are independently testable (mock repositories)
- **Repositories** contain all query logic, easy to swap DB

## WebSocket Architecture

```
Client A ──WS──> Server 1 ──publish──> Redis Channel: board:{id}
Client B ──WS──> Server 1                                │
Client C ──WS──> Server 2 ──subscribe──────────────────> │
                                                          │
                            Server 1 ◄─────broadcast─────┘
                            Server 2 ◄─────broadcast─────┘
```

Each server subscribes to board channels in Redis. Any event published
by any server instance is delivered to all connected clients.

## WebSocket Event Format

```json
{
  "event": "card.moved",
  "payload": {
    "card_id": "uuid",
    "from_column_id": "uuid",
    "to_column_id": "uuid",
    "new_order": 2
  },
  "actor": {
    "id": "uuid",
    "full_name": "John Doe",
    "avatar_url": "..."
  },
  "timestamp": "2025-01-01T12:00:00Z"
}
```

## Frontend State Architecture

```
Pinia Stores
  ├── authStore       — current user, tokens
  ├── workspaceStore  — active workspace, members
  ├── boardStore      — boards list
  ├── kanbanStore     — columns + cards for active board (core state)
  ├── activityStore   — activity log entries
  └── uiStore         — theme, modals, loading states

WebSocket events ──> dispatch to relevant store actions
API calls        ──> same store actions (single source of truth)
```

## Optimistic UI Pattern

```
User drags card
    │
    ├── 1. kanbanStore.moveCard(optimistic) — instant UI update
    ├── 2. API call PATCH /cards/reorder
    │       ├── success: confirm (no-op, already updated)
    │       └── error:   kanbanStore.rollbackMove() — revert UI
    └── 3. WebSocket broadcast to other users
```
