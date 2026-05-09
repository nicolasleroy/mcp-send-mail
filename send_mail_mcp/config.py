from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    return int(raw)


@dataclass(slots=True)
class SmtpConfig:
    host: str
    port: int
    username: str
    password: str
    from_email: str
    from_name: str | None
    reply_to: str | None
    use_starttls: bool
    use_ssl: bool
    timeout_seconds: int
    allow_file_attachments: bool
    allowed_attachment_dirs: tuple[Path, ...]

    @classmethod
    def from_env(cls) -> "SmtpConfig":
        host = os.getenv("SMTP_HOST")
        username = os.getenv("SMTP_USERNAME")
        password = os.getenv("SMTP_PASSWORD")
        from_email = os.getenv("SMTP_FROM")
        if not host:
            raise ValueError("SMTP_HOST is required")
        if not username:
            raise ValueError("SMTP_USERNAME is required")
        if not password:
            raise ValueError("SMTP_PASSWORD is required")
        if not from_email:
            raise ValueError("SMTP_FROM is required")

        raw_dirs = os.getenv("SMTP_ALLOWED_ATTACHMENT_DIRS", "")
        allowed_dirs = tuple(
            Path(part).expanduser().resolve()
            for part in raw_dirs.split(os.pathsep)
            if part.strip()
        )

        use_starttls = _env_bool("SMTP_USE_STARTTLS", True)
        use_ssl = _env_bool("SMTP_USE_SSL", False)
        if use_starttls and use_ssl:
            raise ValueError("SMTP_USE_STARTTLS and SMTP_USE_SSL cannot both be true")

        return cls(
            host=host,
            port=_env_int("SMTP_PORT", 587),
            username=username,
            password=password,
            from_email=from_email,
            from_name=os.getenv("SMTP_FROM_NAME") or None,
            reply_to=os.getenv("SMTP_REPLY_TO") or None,
            use_starttls=use_starttls,
            use_ssl=use_ssl,
            timeout_seconds=_env_int("SMTP_TIMEOUT_SECONDS", 30),
            allow_file_attachments=_env_bool("SMTP_ALLOW_FILE_ATTACHMENTS", False),
            allowed_attachment_dirs=allowed_dirs,
        )
