from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from .config import SmtpConfig
from .smtp_provider import build_message, check_connection, send_message

mcp = FastMCP("send-mail-mcp")


@mcp.tool()
def send_email(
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
) -> dict[str, Any]:
    """Send a rich HTML email using the configured SMTP server."""
    config = SmtpConfig.from_env()
    message, sender_email, recipients = build_message(
        config,
        to=to,
        subject=subject,
        html=html,
        text=text,
        cc=cc,
        bcc=bcc,
        from_email=from_email,
        from_name=from_name,
        reply_to=reply_to,
        attachments=attachments,
    )
    send_message(config, message, sender_email, recipients)
    return {
        "ok": True,
        "recipients": recipients,
        "subject": subject,
        "attachments": len(attachments or []),
    }


@mcp.tool()
def check_smtp_connection() -> dict[str, Any]:
    """Connect and authenticate to the configured SMTP server without sending mail."""
    config = SmtpConfig.from_env()
    check_connection(config)
    return {
        "ok": True,
        "host": config.host,
        "port": config.port,
        "username": config.username,
        "from_email": config.from_email,
        "starttls": config.use_starttls,
        "ssl": config.use_ssl,
    }


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
