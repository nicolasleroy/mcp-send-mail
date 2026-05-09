from __future__ import annotations

import base64
import mimetypes
import smtplib
from email.message import EmailMessage
from email.utils import formataddr, getaddresses
from pathlib import Path
from typing import Any

from .config import SmtpConfig


def _to_list(value: str | list[str] | None) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        items = [part.strip() for part in value.split(",")]
        return [item for item in items if item]
    return [item.strip() for item in value if item and item.strip()]


def _normalize_recipients(*groups: str | list[str] | None) -> list[str]:
    recipients: list[str] = []
    for group in groups:
        recipients.extend(_to_list(group))
    parsed = [email for _, email in getaddresses(recipients) if email]
    if not parsed:
        raise ValueError("At least one recipient is required")
    return parsed


def _check_attachment_path(config: SmtpConfig, path: Path) -> None:
    resolved = path.expanduser().resolve()
    if not config.allow_file_attachments:
        raise ValueError("File attachments are disabled by SMTP_ALLOW_FILE_ATTACHMENTS")
    if config.allowed_attachment_dirs and not any(
        resolved.is_relative_to(allowed_dir) for allowed_dir in config.allowed_attachment_dirs
    ):
        raise ValueError(f"Attachment path is not allowed: {resolved}")


def _attachment_bytes(config: SmtpConfig, attachment: dict[str, Any]) -> tuple[bytes, str]:
    if "content_base64" in attachment:
        return base64.b64decode(attachment["content_base64"]), attachment.get("filename", "attachment")

    path_value = attachment.get("path")
    if not path_value:
        raise ValueError("Attachment must provide either content_base64 or path")
    path = Path(path_value)
    _check_attachment_path(config, path)
    return path.read_bytes(), attachment.get("filename") or path.name


def build_message(
    config: SmtpConfig,
    *,
    to: str | list[str],
    subject: str,
    html: str,
    text: str | None,
    cc: str | list[str] | None,
    bcc: str | list[str] | None,
    from_email: str | None,
    from_name: str | None,
    reply_to: str | None,
    attachments: list[dict[str, Any]] | None,
) -> tuple[EmailMessage, str, list[str]]:
    sender_email = from_email or config.from_email
    sender_name = from_name if from_name is not None else config.from_name
    reply_to_value = reply_to if reply_to is not None else config.reply_to

    recipients = _normalize_recipients(to, cc, bcc)
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = formataddr((sender_name, sender_email)) if sender_name else sender_email
    msg["To"] = ", ".join(_to_list(to))
    if cc:
        msg["Cc"] = ", ".join(_to_list(cc))
    if reply_to_value:
        msg["Reply-To"] = reply_to_value

    msg.set_content(text or "This email contains HTML content. Please use an HTML-capable mail client.")
    msg.add_alternative(html, subtype="html")

    for attachment in attachments or []:
        content, filename = _attachment_bytes(config, attachment)
        mime_type = attachment.get("mime_type") or mimetypes.guess_type(filename)[0] or "application/octet-stream"
        maintype, subtype = mime_type.split("/", 1)
        msg.add_attachment(content, maintype=maintype, subtype=subtype, filename=filename)

    return msg, sender_email, recipients


def _open_client(config: SmtpConfig) -> smtplib.SMTP | smtplib.SMTP_SSL:
    if config.use_ssl:
        client = smtplib.SMTP_SSL(config.host, config.port, timeout=config.timeout_seconds)
    else:
        client = smtplib.SMTP(config.host, config.port, timeout=config.timeout_seconds)

    client.ehlo()
    if config.use_starttls:
        client.starttls()
        client.ehlo()
    client.login(config.username, config.password)
    return client


def check_connection(config: SmtpConfig) -> None:
    with _open_client(config) as client:
        client.noop()


def send_message(
    config: SmtpConfig,
    message: EmailMessage,
    sender_email: str,
    recipients: list[str],
) -> None:
    with _open_client(config) as client:
        client.send_message(message, from_addr=sender_email, to_addrs=recipients)
