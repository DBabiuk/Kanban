"""Periodic job: send email reminders for cards whose deadline is within 24 h.

Design notes:
- ``last_notified_at`` is committed **before** emails are sent.
  This gives at-most-once delivery semantics: if the process crashes after
  the commit but before sending, that notification window is skipped.
  Duplicate spam is more harmful than a missed reminder for a portfolio app.
- Failures are logged and swallowed so one bad address does not abort the
  rest of the batch.
"""
import logging
from datetime import datetime, timezone, timedelta

from sqlalchemy import update

from app.core.config import settings
from app.core.email import send_deadline_reminder
from app.db.session import AsyncSessionLocal
from app.models.card import Card
from app.repositories.card import CardRepository

logger = logging.getLogger(__name__)


async def notify_upcoming_deadlines() -> None:
    """Called by APScheduler every hour."""
    if not settings.NOTIFICATIONS_ENABLED:
        return

    logger.info("Deadline notifier: checking for due-soon cards…")

    async with AsyncSessionLocal() as db:
        cards = await CardRepository(db).get_due_soon()

        if not cards:
            logger.info("Deadline notifier: nothing due soon.")
            return

        # Mark all found cards as notified BEFORE sending emails
        now = datetime.now(timezone.utc)
        card_ids = [c.id for c in cards]
        await db.execute(
            update(Card)
            .where(Card.id.in_(card_ids))
            .values(last_notified_at=now)
        )
        await db.commit()
        logger.info("Deadline notifier: marked %d card(s) as notified.", len(cards))

    # Send emails outside the DB session (avoids holding connection during SMTP)
    sent = 0
    for card in cards:
        if not card.assignees:
            continue
        for user in card.assignees:
            try:
                await send_deadline_reminder(user.email, user.full_name, card)
                sent += 1
            except Exception:
                logger.exception(
                    "Failed to send deadline reminder to %s for card %s",
                    user.email, card.id,
                )

    logger.info("Deadline notifier: sent %d reminder email(s).", sent)
