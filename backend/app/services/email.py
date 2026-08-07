"""Asynchronous Email Delivery Service (Gmail / SMTP)."""
from __future__ import annotations

import asyncio
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.core.config import get_settings


class EmailService:
    @staticmethod
    def send_password_reset_email(to_email: str, name: str, reset_url: str) -> bool:
        """Synchronously send password reset email via SMTP (run in executor for async)."""
        settings = get_settings()

        msg = MIMEMultipart("alternative")
        msg["Subject"] = "Reset your MediaForge password"
        msg["From"] = settings.smtp_from
        msg["To"] = to_email

        text_body = f"""Hi {name},

You requested a password reset for your MediaForge account.

Click the link below to set a new password:
{reset_url}

This link is valid for 1 hour. If you did not request this, please ignore this email.

Best regards,
The MediaForge Team
"""

        html_body = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <style>
    body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #0f172a; color: #f8fafc; margin: 0; padding: 20px; }}
    .card {{ max-width: 520px; margin: 0 auto; background: #1e293b; border-radius: 16px; padding: 32px; border: 1px solid #334155; }}
    .logo {{ font-size: 20px; font-weight: bold; color: #10b981; margin-bottom: 24px; display: flex; align-items: center; gap: 8px; }}
    .btn {{ display: inline-block; background-color: #059669; color: #ffffff !important; padding: 14px 28px; border-radius: 12px; font-weight: 600; text-decoration: none; margin: 24px 0; text-align: center; }}
    .footer {{ font-size: 12px; color: #94a3b8; margin-top: 32px; border-top: 1px solid #334155; padding-top: 16px; }}
  </style>
</head>
<body>
  <div class="card">
    <div class="logo">⚡ MediaForge</div>
    <h2 style="color: #ffffff; margin-top: 0;">Reset Your Password</h2>
    <p>Hi <strong>{name}</strong>,</p>
    <p>We received a request to reset the password for your MediaForge account. Click the button below to choose a new password:</p>
    <a href="{reset_url}" class="btn">Reset Password</a>
    <p style="font-size: 13px; color: #94a3b8;">Or copy and paste this link into your browser:<br><span style="color: #10b981; word-break: break-all;">{reset_url}</span></p>
    <p style="font-size: 13px; color: #94a3b8;">This link will expire in 60 minutes. If you did not request a password reset, no action is needed.</p>
    <div class="footer">MediaForge Production Workspace &copy; 2026</div>
  </div>
</body>
</html>
"""

        msg.attach(MIMEText(text_body, "plain"))
        msg.attach(MIMEText(html_body, "html"))

        try:
            # If using Gmail SMTP or standard TLS
            if settings.smtp_port == 465:
                server = smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=10)
            else:
                server = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10)
                if settings.smtp_tls:
                    server.starttls()

            if settings.smtp_user and settings.smtp_pass:
                server.login(settings.smtp_user, settings.smtp_pass)

            server.sendmail(settings.smtp_from, [to_email], msg.as_string())
            server.quit()
            return True
        except Exception as exc:
            # Log error gracefully if SMTP host is unreachable in local dev mode
            print(f"[EmailService] Failed to send email to {to_email}: {exc}")
            return False

    @classmethod
    async def async_send_password_reset(cls, to_email: str, name: str, reset_url: str) -> bool:
        """Non-blocking async email sender."""
        return await asyncio.to_thread(cls.send_password_reset_email, to_email, name, reset_url)
