import os
import smtplib
from email.message import EmailMessage
import httpx
import logging
from typing import Optional

logger = logging.getLogger("arborai.email")

class EmailService:
    def __init__(self):
        self.provider = os.getenv("EMAIL_PROVIDER", "smtp").lower()
        self.sender_email = os.getenv("EMAIL_FROM", "no-reply@arborai.com")

        # SMTP Config
        self.smtp_host = os.getenv("SMTP_HOST", "localhost")
        self.smtp_port = int(os.getenv("SMTP_PORT", 1025))
        self.smtp_user = os.getenv("SMTP_USER", "")
        self.smtp_password = os.getenv("SMTP_PASSWORD", "")
        self.smtp_tls = os.getenv("SMTP_TLS", "False").lower() in ("true", "1", "yes")

        # HTTP Provider Configs
        self.resend_api_key = os.getenv("RESEND_API_KEY", "")
        self.sendgrid_api_key = os.getenv("SENDGRID_API_KEY", "")
        self.mailgun_api_key = os.getenv("MAILGUN_API_KEY", "")
        self.mailgun_domain = os.getenv("MAILGUN_DOMAIN", "")

    def send_password_reset(self, to_email: str, reset_token: str):
        # The frontend URL for password reset
        frontend_url = os.getenv("FRONTEND_URL", "http://localhost:3000")
        reset_link = f"{frontend_url}/auth/reset-password?token={reset_token}"
        
        subject = "Reset Your Password - ArborAI"
        html_content = f"""
        <html>
            <body>
                <h2>Password Reset Request</h2>
                <p>We received a request to reset your password.</p>
                <p>Click the link below to set a new password:</p>
                <p><a href="{reset_link}">{reset_link}</a></p>
                <p>If you did not request this, please ignore this email.</p>
            </body>
        </html>
        """
        
        try:
            self.send_email(to_email, subject, html_content)
            logger.info(f"Password reset email sent to {to_email} via {self.provider}")
        except Exception as e:
            logger.error(f"Failed to send password reset email to {to_email}: {e}", exc_info=True)
            # In a real app we might retry using Celery, here we raise to let caller know or swallow it
            raise e

    def send_email(self, to_email: str, subject: str, html_content: str):
        if self.provider == "mock":
            print(f"MOCK EMAIL SENT TO: {to_email}", flush=True)
            print(f"SUBJECT: {subject}", flush=True)
            print(f"CONTENT: {html_content}", flush=True)
            return
        elif self.provider == "resend":
            self._send_resend(to_email, subject, html_content)
        elif self.provider == "sendgrid":
            self._send_sendgrid(to_email, subject, html_content)
        elif self.provider == "mailgun":
            self._send_mailgun(to_email, subject, html_content)
        else:
            self._send_smtp(to_email, subject, html_content)

    def _send_smtp(self, to_email: str, subject: str, html_content: str):
        msg = EmailMessage()
        msg['Subject'] = subject
        msg['From'] = self.sender_email
        msg['To'] = to_email
        msg.set_content("Please enable HTML to view this email.")
        msg.add_alternative(html_content, subtype='html')

        with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
            if self.smtp_tls:
                server.starttls()
            if self.smtp_user and self.smtp_password:
                server.login(self.smtp_user, self.smtp_password)
            server.send_message(msg)

    def _send_resend(self, to_email: str, subject: str, html_content: str):
        response = httpx.post(
            "https://api.resend.com/emails",
            headers={
                "Authorization": f"Bearer {self.resend_api_key}",
                "Content-Type": "application/json"
            },
            json={
                "from": self.sender_email,
                "to": [to_email],
                "subject": subject,
                "html": html_content
            },
            timeout=10.0
        )
        response.raise_for_status()

    def _send_sendgrid(self, to_email: str, subject: str, html_content: str):
        response = httpx.post(
            "https://api.sendgrid.com/v3/mail/send",
            headers={
                "Authorization": f"Bearer {self.sendgrid_api_key}",
                "Content-Type": "application/json"
            },
            json={
                "personalizations": [{"to": [{"email": to_email}]}],
                "from": {"email": self.sender_email},
                "subject": subject,
                "content": [{"type": "text/html", "value": html_content}]
            },
            timeout=10.0
        )
        response.raise_for_status()

    def _send_mailgun(self, to_email: str, subject: str, html_content: str):
        response = httpx.post(
            f"https://api.mailgun.net/v3/{self.mailgun_domain}/messages",
            auth=("api", self.mailgun_api_key),
            data={
                "from": self.sender_email,
                "to": to_email,
                "subject": subject,
                "html": html_content
            },
            timeout=10.0
        )
        response.raise_for_status()

email_service = EmailService()
