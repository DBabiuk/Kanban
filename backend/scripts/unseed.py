#!/usr/bin/env python3
"""
Remove all demo data created by seed.py.

Usage (stack must be running):
    docker compose exec backend python scripts/unseed.py

Deletes every user whose email ends with '@seed.taskflow' and all workspaces
they own (boards, columns, cards cascade automatically via FK ON DELETE CASCADE).
Real user data is never touched.
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app.models  # noqa: F401 — registers all ORM mappers before use

from sqlalchemy import select

from app.db.session import AsyncSessionLocal
from app.models.user import User
from app.models.workspace import Workspace

SEED_DOMAIN = "seed.taskflow"


async def main() -> None:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(User).where(User.email.like(f"%@{SEED_DOMAIN}"))
        )
        seed_users = list(result.scalars().all())

        if not seed_users:
            print("No seed data found — nothing to do.")
            return

        # Delete workspaces owned by seed users (cascades to boards/columns/cards)
        for user in seed_users:
            ws_result = await session.execute(
                select(Workspace).where(Workspace.owner_id == user.id)
            )
            for ws in ws_result.scalars().all():
                await session.delete(ws)

        # Delete seed users (cascades to workspace membership, refresh tokens)
        for user in seed_users:
            await session.delete(user)

        await session.commit()

    print(f"Removed {len(seed_users)} seed user(s) and all associated data.")


asyncio.run(main())
