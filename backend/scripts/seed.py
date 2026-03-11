#!/usr/bin/env python3
"""
Populate the database with realistic demo data.

Usage (stack must be running):
    docker compose exec backend python scripts/seed.py

All seed objects are marked with the '@seed.taskflow' email domain so
unseed.py can identify and remove them without touching real user data.

Logins created:
    demo@seed.taskflow  /  demo1234   (workspace owner)
    alice@seed.taskflow /  demo1234
    bob@seed.taskflow   /  demo1234
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app.models  # noqa: F401 — registers all ORM mappers before use

from sqlalchemy import select

from app.core.security import hash_password
from app.db.session import AsyncSessionLocal
from app.models.board import Board, Column
from app.models.card import Card, CardAssignee, CardLabel, Label, Priority
from app.models.user import User
from app.models.workspace import Workspace, WorkspaceMember, WorkspaceRole

SEED_DOMAIN = "seed.taskflow"

_USERS = [
    {"email": f"demo@{SEED_DOMAIN}",  "full_name": "Demo User",  "password": "demo1234"},
    {"email": f"alice@{SEED_DOMAIN}", "full_name": "Alice Chen",  "password": "demo1234"},
    {"email": f"bob@{SEED_DOMAIN}",   "full_name": "Bob Smith",   "password": "demo1234"},
]

_COLUMNS = ["Backlog", "In Progress", "Review", "Done"]

_LABELS = [
    {"name": "Bug",         "color": "#ef4444"},
    {"name": "Feature",     "color": "#3b82f6"},
    {"name": "Improvement", "color": "#22c55e"},
    {"name": "Urgent",      "color": "#f97316"},
]

# (title, column_index, priority, [label_names], assignee_index)
_CARDS = [
    ("Set up CI/CD pipeline",       0, Priority.high,   ["Feature"],               0),
    ("Write API documentation",     0, Priority.medium, ["Improvement"],            1),
    ("Fix login timeout bug",       0, Priority.urgent, ["Bug", "Urgent"],          2),
    ("Design new dashboard UI",     0, Priority.low,    ["Feature"],                1),
    ("Add dark mode support",       1, Priority.medium, ["Feature"],                0),
    ("Optimise database queries",   1, Priority.high,   ["Improvement"],            1),
    ("WebSocket reconnect logic",   1, Priority.medium, ["Feature", "Bug"],         2),
    ("Review PR: auth module",      2, Priority.low,    [],                         0),
    ("Review PR: drag-and-drop",    2, Priority.medium, ["Bug"],                    1),
    ("Deploy to staging",           2, Priority.high,   [],                         2),
    ("Release v1.0",                3, Priority.high,   ["Feature"],                0),
    ("Update dependencies",         3, Priority.low,    ["Improvement"],            1),
]


async def main() -> None:
    async with AsyncSessionLocal() as session:
        # ── Idempotency check ──────────────────────────────────────────────
        already = await session.scalar(
            select(User).where(User.email == f"demo@{SEED_DOMAIN}")
        )
        if already:
            print("Seed data already present — skipping. Run unseed.py first to reseed.")
            return

        # ── Users ──────────────────────────────────────────────────────────
        users: list[User] = []
        for u in _USERS:
            user = User(
                email=u["email"],
                full_name=u["full_name"],
                hashed_password=hash_password(u["password"]),
            )
            session.add(user)
            users.append(user)
        await session.flush()

        # ── Workspace ──────────────────────────────────────────────────────
        workspace = Workspace(
            name="[DEMO] TaskFlow",
            slug="demo-taskflow",
            owner_id=users[0].id,
        )
        session.add(workspace)
        await session.flush()

        session.add(WorkspaceMember(
            workspace_id=workspace.id, user_id=users[0].id, role=WorkspaceRole.owner,
        ))
        for user in users[1:]:
            session.add(WorkspaceMember(
                workspace_id=workspace.id, user_id=user.id, role=WorkspaceRole.member,
            ))

        # ── Board ──────────────────────────────────────────────────────────
        board = Board(workspace_id=workspace.id, title="Product Roadmap")
        session.add(board)
        await session.flush()

        # ── Columns ────────────────────────────────────────────────────────
        columns: list[Column] = []
        for idx, title in enumerate(_COLUMNS):
            col = Column(board_id=board.id, title=title, order=idx)
            session.add(col)
            columns.append(col)
        await session.flush()

        # ── Labels ─────────────────────────────────────────────────────────
        label_map: dict[str, Label] = {}
        for ldata in _LABELS:
            lbl = Label(board_id=board.id, name=ldata["name"], color=ldata["color"])
            session.add(lbl)
            label_map[ldata["name"]] = lbl
        await session.flush()

        # ── Cards ──────────────────────────────────────────────────────────
        col_order = [0] * len(_COLUMNS)
        for title, col_idx, priority, label_names, assignee_idx in _CARDS:
            card = Card(
                column_id=columns[col_idx].id,
                board_id=board.id,
                title=title,
                priority=priority,
                order=col_order[col_idx],
                created_by=users[assignee_idx].id,
            )
            session.add(card)
            col_order[col_idx] += 1
            await session.flush()

            for lname in label_names:
                session.add(CardLabel(card_id=card.id, label_id=label_map[lname].id))
            session.add(CardAssignee(card_id=card.id, user_id=users[assignee_idx].id))

        await session.commit()

    print("Seed complete.")
    print(f"  Workspace : [DEMO] TaskFlow")
    print(f"  Board     : Product Roadmap  ({len(_CARDS)} cards, {len(_COLUMNS)} columns)")
    print(f"  Logins (password: demo1234):")
    for u in _USERS:
        print(f"    {u['email']}")


asyncio.run(main())
