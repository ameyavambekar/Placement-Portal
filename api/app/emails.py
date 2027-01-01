"""Sending email. "smtp" works with any provider that offers SMTP, including Amazon SES
and Resend, so choosing one means filling in settings, not changing code. "outbox"
writes each message to a file, for development and tests."""

import smtplib
import ssl
import time
import uuid
from email.message import EmailMessage

from .config import Settings
from .errors import log_failure


def send(settings: Settings, to: str, subject: str, text: str) -> None:
    """Runs after the response is sent, so a failure is logged rather than raised."""
    try:
        if settings.email_backend == "smtp":
            _send_smtp(settings, to, subject, text)
        else:
            _write_outbox(settings, to, subject, text)
    except Exception as e:
        log_failure("Sending an email failed", e)


def _send_smtp(settings: Settings, to: str, subject: str, text: str) -> None:
    message = EmailMessage()
    message["From"] = settings.email_from
    message["To"] = to
    message["Subject"] = subject
    message.set_content(text)
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as smtp:
        smtp.starttls(context=ssl.create_default_context())
        if settings.smtp_username:
            smtp.login(settings.smtp_username, settings.smtp_password)
        smtp.send_message(message)


def _write_outbox(settings: Settings, to: str, subject: str, text: str) -> None:
    settings.outbox_dir.mkdir(parents=True, exist_ok=True)
    name = f"{time.time_ns()}-{uuid.uuid4().hex[:6]}"
    content = f"To: {to}\nSubject: {subject}\n\n{text}"
    # Written under another name first, so a reader never sees half a message.
    part = settings.outbox_dir / f"{name}.part"
    part.write_text(content, encoding="utf-8")
    part.rename(settings.outbox_dir / f"{name}.txt")


def confirm_address(settings: Settings, to: str, token: str) -> tuple[str, str, str]:
    link = f"{settings.website_url}/confirm-email?token={token}"
    return (
        to,
        "Confirm your email address",
        "Someone, hopefully you, registered on the SPPU Placement Portal with this "
        f"address.\n\nConfirm it here:\n{link}\n\nThe link works once, for 24 hours. "
        "If you did not register, ignore this email and do not open the link.\n",
    )


def already_registered(settings: Settings, to: str) -> tuple[str, str, str]:
    return (
        to,
        "You already have an account",
        "Someone, hopefully you, tried to register on the SPPU Placement Portal with "
        "this address, which already has an account.\n\n"
        f"Sign in: {settings.website_url}/sign-in\n"
        f"Forgotten your password? {settings.website_url}/forgot-password\n\n"
        "If this was not you, you can ignore this email.\n",
    )


def reset_password(settings: Settings, to: str, token: str) -> tuple[str, str, str]:
    link = f"{settings.website_url}/reset-password?token={token}"
    return (
        to,
        "Reset your password",
        "Someone, hopefully you, asked to reset the password for your SPPU Placement "
        f"Portal account.\n\nChoose a new one here:\n{link}\n\nThe link works once, for "
        "one hour. If you did not ask for this, ignore this email.\n",
    )
