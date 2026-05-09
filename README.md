# send-mail-mcp

Small MCP server for sending rich HTML emails through SMTP. It is designed to run locally or on a server and works with providers such as Gmail SMTP, Outlook / Microsoft 365 SMTP, Amazon SES SMTP, Postmark SMTP, Mailgun SMTP, and SendGrid SMTP.

## Install

```powershell
uv sync
```

Run the server:

```powershell
uv run python -m send_mail_mcp.server
```

Typical MCP client command:

```powershell
uv --directory D:\opt\packages\send-mail-mcp run python -m send_mail_mcp.server
```

## Configuration

Configuration is read from environment variables.

```env
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your.name@gmail.com
SMTP_PASSWORD=your_app_password
SMTP_FROM=your.name@gmail.com
SMTP_USE_STARTTLS=true
SMTP_USE_SSL=false
```

Gmail:

- Use `smtp.gmail.com`.
- Use port `587` with STARTTLS, or `465` with SSL.
- Use a Google App Password, not your normal account password.

### Create a Google App Password for Gmail

Gmail SMTP requires an App Password when your Google account uses 2-Step Verification.

1. Open [Google App Passwords](https://myaccount.google.com/apppasswords).
2. Sign in with the Gmail account you want this MCP server to send from.
3. If Google asks you to enable 2-Step Verification first, open [2-Step Verification](https://myaccount.google.com/signinoptions/two-step-verification) and enable it.
4. Return to [App Passwords](https://myaccount.google.com/apppasswords).
5. Create a new app password named `send-mail-mcp`.
6. Copy the 16-character password that Google shows.
7. Use that value as `SMTP_PASSWORD`.

Example Gmail `.env`:

```env
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your.name@gmail.com
SMTP_PASSWORD=your_16_character_app_password
SMTP_FROM=your.name@gmail.com
SMTP_USE_STARTTLS=true
SMTP_USE_SSL=false
```

Google shows the app password only once. If you lose it, delete the old one and create a new app password. App Passwords may be unavailable for accounts using Advanced Protection, security-key-only 2-Step Verification, or some work/school organization policies.

Outlook / Microsoft 365:

- Use `smtp.office365.com`.
- Use port `587` with STARTTLS.
- SMTP AUTH must be enabled for the mailbox or tenant.
- If your organization blocks SMTP auth, Microsoft Graph is the better backend to add next.

Optional variables:

```env
SMTP_FROM_NAME=Your Name
SMTP_REPLY_TO=reply-to@example.com
SMTP_TIMEOUT_SECONDS=30
SMTP_ALLOW_FILE_ATTACHMENTS=false
SMTP_ALLOWED_ATTACHMENT_DIRS=
```

`SMTP_ALLOWED_ATTACHMENT_DIRS` is a semicolon-separated list on Windows and a colon-separated list on Linux/macOS. If it is empty and file attachments are enabled, any readable file path supplied by the MCP client is allowed.

## Tools

### `send_email`

Sends an email with HTML content.

Arguments:

- `to`: string or list of recipient email addresses
- `subject`: subject line
- `html`: HTML body
- `text`: optional plain-text body
- `cc`: optional string or list
- `bcc`: optional string or list
- `from_email`: optional sender override
- `from_name`: optional sender display name override
- `reply_to`: optional reply-to address
- `attachments`: optional list

Attachment entries can use inline base64 content:

```json
{
  "filename": "report.pdf",
  "content_base64": "...",
  "mime_type": "application/pdf"
}
```

Or local paths, if enabled:

```json
{
  "path": "D:\\reports\\report.pdf",
  "filename": "report.pdf"
}
```

### `check_smtp_connection`

Connects to the configured SMTP server and authenticates, without sending an email.

## Example MCP Client Config

```json
{
  "mcpServers": {
    "send-mail": {
      "command": "uv",
      "args": [
        "--directory",
        "D:\\opt\\packages\\send-mail-mcp",
        "run",
        "python",
        "-m",
        "send_mail_mcp.server"
      ],
      "env": {
        "SMTP_HOST": "smtp.gmail.com",
        "SMTP_PORT": "587",
        "SMTP_USERNAME": "your.name@gmail.com",
        "SMTP_PASSWORD": "your_app_password",
        "SMTP_FROM": "your.name@gmail.com",
        "SMTP_USE_STARTTLS": "true"
      }
    }
  }
}
```
