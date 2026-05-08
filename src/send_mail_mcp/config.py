from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def _get_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _get_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer") from exc


def _get_allowed_dirs() -> list[Path]:
    raw = os.getenv("SMTP_ALLOWED_ATTACHMENT_DIRS", "")
    if not raw.strip():
        return []

    parts = raw.split(os.pathsep)
    return [Path(part).expanduser().resolve() for part in parts if part.strip()]


@dataclass(frozen=True)
class SmtpConfig:
    host: str
    port: int
    username: str | None
    password: str | None
    from_email: str
    from_name: str | None
    reply_to: str | None
    use_starttls: bool
    use_ssl: bool
    timeout_seconds: int
    allow_file_attachments: bool
    allowed_attachment_dirs: list[Path]

    @classmethod
    def from_env(cls) -> "SmtpConfig":
        host = os.getenv("SMTP_HOST", "").strip()
        if not host:
            raise ValueError("SMTP_HOST is required")

        from_email = os.getenv("SMTP_FROM", "").strip()
        username = os.getenv("SMTP_USERNAME", "").strip() or None
        password = os.getenv("SMTP_PASSWORD", "").strip() or None

        if not from_email:
            from_email = username or ""
        if not from_email:
            raise ValueError("SMTP_FROM is required when SMTP_USERNAME is not set")

        use_ssl = _get_bool("SMTP_USE_SSL", False)
        port = _get_int("SMTP_PORT", 465 if use_ssl else 587)

        config = cls(
            host=host,
            port=port,
            username=username,
            password=password,
            from_email=from_email,
            from_name=os.getenv("SMTP_FROM_NAME", "").strip() or None,
            reply_to=os.getenv("SMTP_REPLY_TO", "").strip() or None,
            use_starttls=_get_bool("SMTP_USE_STARTTLS", not use_ssl),
            use_ssl=use_ssl,
            timeout_seconds=_get_int("SMTP_TIMEOUT_SECONDS", 30),
            allow_file_attachments=_get_bool("SMTP_ALLOW_FILE_ATTACHMENTS", False),
            allowed_attachment_dirs=_get_allowed_dirs(),
        )

        if config.use_ssl and config.use_starttls:
            raise ValueError("SMTP_USE_SSL and SMTP_USE_STARTTLS cannot both be true")

        if bool(config.username) != bool(config.password):
            raise ValueError("SMTP_USERNAME and SMTP_PASSWORD must be set together")

        return config
