"""Async email helpers.

In development, point SMTP_HOST/SMTP_PORT at MailHog (default: localhost:1025).
In production, set SMTP credentials and enable TLS via SMTP_USE_TLS=true.
"""
import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import aiosmtplib

from app.core.config import settings

logger = logging.getLogger(__name__)


async def send_email(to: str, subject: str, html: str) -> None:
    """Low-level async SMTP send.  Raises on failure."""
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = settings.EMAILS_FROM
    msg["To"] = to
    msg.attach(MIMEText(html, "html"))

    kwargs: dict = {"hostname": settings.SMTP_HOST, "port": settings.SMTP_PORT}
    if settings.SMTP_USER:
        kwargs["username"] = settings.SMTP_USER
        kwargs["password"] = settings.SMTP_PASSWORD

    await aiosmtplib.send(msg, **kwargs)
    logger.debug("Email sent to %s — %s", to, subject)


async def send_deadline_reminder(to_email: str, user_name: str, card) -> None:
    """Send a deadline-approaching reminder for a single card–assignee pair."""
    deadline_str = card.deadline.strftime("%d %b %Y, %H:%M UTC")
    board_url = f"{settings.FRONTEND_URL}/boards/{card.board_id}"
    column_name = card.column.title if card.column else "—"

    subject = f"[TaskFlow] Deadline reminder: {card.title}"
    html = f"""
    <div style="font-family: sans-serif; max-width: 600px; margin: 0 auto;
                color: #111827; line-height: 1.6;">
      <h2 style="color: #4f46e5; margin-bottom: 4px;">⏰ Deadline approaching</h2>
      <p>Hi <strong>{user_name}</strong>,</p>
      <p>A card assigned to you is due within the next 24 hours:</p>

      <div style="background: #f3f4f6; border-radius: 8px; padding: 16px 20px;
                  margin: 20px 0; border-left: 4px solid #4f46e5;">
        <h3 style="margin: 0 0 8px; font-size: 16px;">{card.title}</h3>
        <p style="margin: 4px 0; color: #6b7280; font-size: 14px;">
          Column: <strong>{column_name}</strong>
        </p>
        <p style="margin: 8px 0 0; color: #ef4444; font-weight: 600; font-size: 14px;">
          Deadline: {deadline_str}
        </p>
      </div>

      <a href="{board_url}"
         style="display: inline-block; background: #4f46e5; color: #fff;
                padding: 10px 22px; border-radius: 6px; text-decoration: none;
                font-weight: 600; font-size: 14px;">
        Open Board →
      </a>

      <p style="color: #9ca3af; font-size: 12px; margin-top: 32px;">
        You're receiving this because you're assigned to this card on TaskFlow.
      </p>
    </div>
    """

    await send_email(to_email, subject, html)
