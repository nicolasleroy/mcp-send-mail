from __future__ import annotations

import base64
import mimetypes
import smtplib
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import formataddr
from pathlib import Path
from typing import Any

from .config import SmtpConfig


@dataclass(frozen=True)
class Attachment:
    filename: str
    content: bytes
    mime_type: str


def normalize_addresses(value: str | list[str] | None, field_name: str) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        addresses = [part.strip() for part in value.split(",")]
    elif isinstance(value, list):
        addresses = [str(part).strip() for part in value]
    else:
        raise ValueError(f"{field_name} must be a string or list of strings")

    addresses = [address for address in addresses if address]
    if not addresses and field_name == "to":
        raise ValueError("to must include at least one recipient")
    return addresses


def build_message(
    config: SmtpConfig,
    *,
    to: str | list[str],
    subject: str,
    html: str,
    text: str | None = None,
    cc: str | list[str] | None = None,
    bcc: str | list[str] | None = None,
    from_email: str | None = None,
    from_name: str | None = None,
    reply_to: str | None = None,
    attachments: list[dict[str, Any]] | None = None,
) -> tuple[EmailMessage, str, list[str]]:
    recipients = normalize_addresses(to, "to")
    cc_recipients = normalize_addresses(cc, "cc")
    bcc_recipients = normalize_addresses(bcc, "bcc")

    sender_email = (from_email or config.from_email).strip()
    sender_name = from_name if from_name is not None else config.from_name
    sender = formataddr((sender_name or "", sender_email))

    message = EmailMessage()
    message["From"] = sender
    message["To"] = ", ".join(recipients)
    if cc_recipients:
        message["Cc"] = ", ".join(cc_recipients)
    message["Subject"] = subject

    effective_reply_to = (reply_to or config.reply_to or "").strip()
    if effective_reply_to:
        message["Reply-To"] = effective_reply_to

    message.set_content(text or _html_to_basic_text(html))
    message.add_alternative(html, subtype="html")

    for attachment in _load_attachments(config, attachments or []):
        maintype, subtype = attachment.mime_type.split("/", 1)
        message.add_attachment(
            attachment.content,
            maintype=maintype,
            subtype=subtype,
            filename=attachment.filename,
        )

    return message, sender_email, recipients + cc_recipients + bcc_recipients


def send_message(
    config: SmtpConfig,
    message: EmailMessage,
    sender_email: str,
    recipients: list[str],
) -> None:
    with _connect(config) as smtp:
        smtp.send_message(message, from_addr=sender_email, to_addrs=recipients)


def check_connection(config: SmtpConfig) -> None:
    with _connect(config):
        return None


def _connect(config: SmtpConfig) -> smtplib.SMTP:
    smtp_cls = smtplib.SMTP_SSL if config.use_ssl else smtplib.SMTP
    smtp = smtp_cls(config.host, config.port, timeout=config.timeout_seconds)
    try:
        smtp.ehlo()
        if config.use_starttls:
            smtp.starttls()
            smtp.ehlo()
        if config.username and config.password:
            smtp.login(config.username, config.password)
        return smtp
    except Exception:
        smtp.close()
        raise


def _load_attachments(config: SmtpConfig, attachments: list[dict[str, Any]]) -> list[Attachment]:
    loaded: list[Attachment] = []

    for index, raw in enumerate(attachments):
        if not isinstance(raw, dict):
            raise ValueError(f"attachments[{index}] must be an object")

        filename = str(raw.get("filename") or "").strip()
        mime_type = str(raw.get("mime_type") or "").strip()
        content_base64 = raw.get("content_base64")
        path = raw.get("path")

        if content_base64:
            content = base64.b64decode(str(content_base64), validate=True)
            if not filename:
                raise ValueError(f"attachments[{index}].filename is required with content_base64")
        elif path:
            attachment_path = _resolve_attachment_path(config, Path(str(path)))
            content = attachment_path.read_bytes()
            filename = filename or attachment_path.name
        else:
            raise ValueError(
                f"attachments[{index}] must include either content_base64 or path"
            )

        if not mime_type:
            mime_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"
        if "/" not in mime_type:
            raise ValueError(f"attachments[{index}].mime_type must look like type/subtype")

        loaded.append(Attachment(filename=filename, content=content, mime_type=mime_type))

    return loaded


def _resolve_attachment_path(config: SmtpConfig, path: Path) -> Path:
    if not config.allow_file_attachments:
        raise ValueError("File attachments are disabled. Set SMTP_ALLOW_FILE_ATTACHMENTS=true.")

    resolved = path.expanduser().resolve()
    if not resolved.is_file():
        raise ValueError(f"Attachment path does not exist or is not a file: {resolved}")

    if not config.allowed_attachment_dirs:
        return resolved

    for allowed_dir in config.allowed_attachment_dirs:
        if resolved == allowed_dir or allowed_dir in resolved.parents:
            return resolved

    raise ValueError(f"Attachment path is outside SMTP_ALLOWED_ATTACHMENT_DIRS: {resolved}")


def _html_to_basic_text(html: str) -> str:
    text = html
    replacements = {
        "<br>": "\n",
        "<br/>": "\n",
        "<br />": "\n",
        "</p>": "\n\n",
        "</div>": "\n",
        "</li>": "\n",
    }
    for source, target in replacements.items():
        text = text.replace(source, target)

    inside_tag = False
    output: list[str] = []
    for char in text:
        if char == "<":
            inside_tag = True
            continue
        if char == ">":
            inside_tag = False
            continue
        if not inside_tag:
            output.append(char)

    return " ".join("".join(output).split())
