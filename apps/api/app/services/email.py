import os
import httpx
import logging
import time
from typing import Optional

logger = logging.getLogger("arborai.email")

class EmailError(Exception):
    """Base exception for email service errors."""
    pass

class EmailDeliveryError(EmailError):
    """Raised when email delivery fails after retries."""
    pass

class EmailConfigurationError(EmailError):
    """Raised when email service is misconfigured."""
    pass

class EmailService:
    def __init__(self):
        self.resend_api_key = os.getenv("RESEND_API_KEY", "")
        self.sender_email = os.getenv("RESEND_FROM_EMAIL", "no-reply@arborai.com")
        self.sender_name = os.getenv("RESEND_FROM_NAME", "ArborAI")

        if not self.resend_api_key or not self.resend_api_key.strip():
            logger.error("RESEND_API_KEY is missing from environment. Fail fast.")
            raise EmailConfigurationError("RESEND_API_KEY must be configured in environment.")

    def _get_layout(self, title: str, inner_html: str) -> str:
        """Standard responsive ArborAI branded HTML layout."""
        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>{title}</title>
            <style>
                body {{
                    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
                    background-color: #0b1120;
                    color: #f1f5f9;
                    margin: 0;
                    padding: 0;
                    -webkit-font-smoothing: antialiased;
                }}
                .wrapper {{
                    width: 100%;
                    table-layout: fixed;
                    background-color: #0b1120;
                    padding: 40px 0;
                }}
                .container {{
                    max-width: 600px;
                    margin: 0 auto;
                    background-color: #0f172a;
                    border: 1px solid rgba(255, 255, 255, 0.1);
                    border-radius: 16px;
                    overflow: hidden;
                    box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.3);
                }}
                .header {{
                    padding: 32px;
                    text-align: center;
                    border-bottom: 1px solid rgba(255, 255, 255, 0.05);
                    background: linear-gradient(135deg, rgba(16, 185, 129, 0.1), transparent);
                }}
                .logo {{
                    font-size: 24px;
                    font-weight: 800;
                    color: #10b981;
                    text-decoration: none;
                    letter-spacing: -0.025em;
                }}
                .content {{
                    padding: 32px;
                    line-height: 1.6;
                    color: #cbd5e1;
                }}
                h1 {{
                    font-size: 22px;
                    font-weight: 700;
                    color: #ffffff;
                    margin-top: 0;
                    margin-bottom: 16px;
                }}
                p {{
                    margin: 0 0 16px;
                    font-size: 15px;
                }}
                .btn {{
                    display: inline-block;
                    background-color: #10b981;
                    color: #090d16 !important;
                    font-weight: 700;
                    font-size: 14px;
                    text-decoration: none;
                    padding: 12px 24px;
                    border-radius: 8px;
                    margin: 16px 0;
                    text-align: center;
                }}
                .footer {{
                    padding: 24px 32px;
                    text-align: center;
                    font-size: 12px;
                    color: #64748b;
                    border-top: 1px solid rgba(255, 255, 255, 0.05);
                    background-color: #090d16;
                }}
                .footer a {{
                    color: #10b981;
                    text-decoration: none;
                }}
            </style>
        </head>
        <body>
            <div class="wrapper">
                <div class="container">
                    <div class="header">
                        <a href="https://arborai.com" class="logo">ArborAI</a>
                    </div>
                    <div class="content">
                        {inner_html}
                    </div>
                    <div class="footer">
                        <p>&copy; {time.strftime('%Y')} ArborAI. All rights reserved.</p>
                        <p>If you have any questions, contact us at <a href="mailto:support@arborai.com">support@arborai.com</a></p>
                    </div>
                </div>
            </div>
        </body>
        </html>
        """

    def send_raw_email(self, to_email: str, subject: str, html_content: str, text_content: str):
        """Sends email using Resend API with HTTPX, including exponential backoff retry logic."""
        url = "https://api.resend.com/emails"
        headers = {
            "Authorization": f"Bearer {self.resend_api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "from": f"{self.sender_name} <{self.sender_email}>",
            "to": [to_email],
            "subject": subject,
            "html": html_content,
            "text": text_content
        }

        max_retries = 3
        delay = 1.0  # initial delay in seconds

        for attempt in range(1, max_retries + 1):
            try:
                logger.info(f"Sending email to {to_email} (Attempt {attempt}/{max_retries})")
                response = httpx.post(url, headers=headers, json=payload, timeout=10.0)
                response.raise_for_status()
                logger.info(f"Successfully sent email to {to_email} via Resend")
                return
            except httpx.HTTPStatusError as e:
                logger.warning(f"Resend HTTP error on attempt {attempt}: {e.response.status_code} - {e.response.text}")
                if attempt == max_retries:
                    raise EmailDeliveryError(f"HTTP error delivering email to {to_email}: {e}")
            except httpx.RequestError as e:
                logger.warning(f"Resend Network error on attempt {attempt}: {e}")
                if attempt == max_retries:
                    raise EmailDeliveryError(f"Network error delivering email to {to_email}: {e}")
            
            time.sleep(delay)
            delay *= 2.0  # exponential backoff

    # 1. Welcome Email
    def send_welcome(self, to_email: str, user_name: str):
        subject = "Welcome to ArborAI!"
        inner_html = f"""
        <h1>Welcome, {user_name}!</h1>
        <p>Thank you for signing up for ArborAI. We're thrilled to help you run your tree service operation from one polished control plane.</p>
        <p>You can manage your jobs, coordinate dispatch schedules, run AI hazard and risk estimations, and monitor billing directly within our dashboard.</p>
        <p>Click below to jump straight into your dashboard:</p>
        <a href="{os.getenv('FRONTEND_URL', 'http://localhost:3000')}/dashboard" class="btn">Get Started</a>
        """
        text = f"Welcome, {user_name}! Thank you for signing up for ArborAI. Get started at: {os.getenv('FRONTEND_URL', 'http://localhost:3000')}/dashboard"
        self.send_raw_email(to_email, subject, self._get_layout(subject, inner_html), text)

    # 2. Verify Email
    def send_verification(self, to_email: str, token: str):
        subject = "Verify Your Email - ArborAI"
        verify_link = f"{os.getenv('FRONTEND_URL', 'http://localhost:3000')}/auth/verify-email?token={token}"
        inner_html = f"""
        <h1>Verify Your Email Address</h1>
        <p>Welcome! Please verify your email address to complete your account setup and activate your workspace.</p>
        <p>Click the button below to confirm your email:</p>
        <div style="text-align: center;">
            <a href="{verify_link}" class="btn">Verify Email</a>
        </div>
        <p>Or copy and paste this link in your browser:</p>
        <p><a href="{verify_link}" style="color: #10b981;">{verify_link}</a></p>
        """
        text = f"Please verify your email address to complete your account setup: {verify_link}"
        self.send_raw_email(to_email, subject, self._get_layout(subject, inner_html), text)

    # 3. Forgot Password
    def send_password_reset(self, to_email: str, reset_token: str):
        subject = "Reset Your Password - ArborAI"
        reset_link = f"{os.getenv('FRONTEND_URL', 'http://localhost:3000')}/auth/reset-password?token={reset_token}"
        inner_html = f"""
        <h1>Password Reset Request</h1>
        <p>We received a request to reset the password for your ArborAI account.</p>
        <p>Click the button below to choose a new password:</p>
        <div style="text-align: center;">
            <a href="{reset_link}" class="btn">Reset Password</a>
        </div>
        <p>Or copy and paste this link in your browser:</p>
        <p><a href="{reset_link}" style="color: #10b981;">{reset_link}</a></p>
        <p>If you did not make this request, you can safely ignore this email.</p>
        """
        text = f"Reset your password by visiting this link: {reset_link}"
        self.send_raw_email(to_email, subject, self._get_layout(subject, inner_html), text)

    # 4. Invitation
    def send_invitation(self, to_email: str, invite_token: str, inviter_name: str, workspace_name: str):
        subject = f"Invite to join {workspace_name} on ArborAI"
        invite_link = f"{os.getenv('FRONTEND_URL', 'http://localhost:3000')}/auth/accept-invite?token={invite_token}"
        inner_html = f"""
        <h1>You've Been Invited!</h1>
        <p><strong>{inviter_name}</strong> has invited you to join their workspace <strong>{workspace_name}</strong> on ArborAI.</p>
        <p>ArborAI helps tree service operations manage dispatch scheduling, AI hazard calculations, CRM lists, and invoice pipelines.</p>
        <p>Click below to accept the invitation and configure your account:</p>
        <div style="text-align: center;">
            <a href="{invite_link}" class="btn">Accept Invitation</a>
        </div>
        <p>Or copy and paste this link in your browser:</p>
        <p><a href="{invite_link}" style="color: #10b981;">{invite_link}</a></p>
        """
        text = f"{inviter_name} has invited you to join their workspace {workspace_name} on ArborAI. Accept here: {invite_link}"
        self.send_raw_email(to_email, subject, self._get_layout(subject, inner_html), text)

    # 5. Subscription Created / Confirmation
    def send_subscription_confirmation(self, to_email: str, plan_name: str):
        subject = "Subscription Activated - ArborAI"
        inner_html = f"""
        <h1>Your Subscription is Active</h1>
        <p>Thanks for upgrading! Your subscription to the <strong>{plan_name}</strong> plan is now active.</p>
        <p>Your team now has complete access to premium dispatch metrics, high-volume AI canopy calculations, and unlimited client imports.</p>
        """
        text = f"Your subscription to the {plan_name} plan is now active. Thank you for your support!"
        self.send_raw_email(to_email, subject, self._get_layout(subject, inner_html), text)

    # 6. Invoice Receipt
    def send_invoice(self, to_email: str, amount: str, invoice_url: Optional[str] = None):
        subject = "Your ArborAI Invoice Receipt"
        inner_html = f"""
        <h1>Payment Received</h1>
        <p>Thank you for your payment of <strong>{amount}</strong>.</p>
        {"<p>You can view and download your full PDF invoice here:</p>" if invoice_url else ""}
        {f'<p><a href="{invoice_url}" style="color: #10b981;">Download Invoice PDF</a></p>' if invoice_url else ""}
        """
        text = f"Thank you for your payment of {amount}. " + (f"Download invoice PDF here: {invoice_url}" if invoice_url else "")
        self.send_raw_email(to_email, subject, self._get_layout(subject, inner_html), text)

    # 7. Trial Ending
    def send_trial_ending(self, to_email: str, days_left: int):
        subject = f"Your ArborAI trial ends in {days_left} days"
        inner_html = f"""
        <h1>Your Trial is Ending Soon</h1>
        <p>This is a quick reminder that your 14-day free trial of ArborAI will end in <strong>{days_left} days</strong>.</p>
        <p>To avoid any disruption to your scheduling board and automated quotes pipeline, select a plan now:</p>
        <div style="text-align: center;">
            <a href="{os.getenv('FRONTEND_URL', 'http://localhost:3000')}/dashboard/billing" class="btn">Select a Plan</a>
        </div>
        """
        text = f"Your trial of ArborAI ends in {days_left} days. Select a plan at: {os.getenv('FRONTEND_URL', 'http://localhost:3000')}/dashboard/billing"
        self.send_raw_email(to_email, subject, self._get_layout(subject, inner_html), text)

    # 8. Subscription Cancelled
    def send_subscription_cancelled(self, to_email: str):
        subject = "Subscription Cancelled - ArborAI"
        inner_html = f"""
        <h1>Subscription Cancelled</h1>
        <p>Your subscription has been cancelled. Your account access will continue until the end of your current billing period.</p>
        <p>We're sorry to see you go! If there's anything we can do to win you back, please email us directly.</p>
        """
        text = f"Your subscription has been cancelled. If we can improve, please let us know."
        self.send_raw_email(to_email, subject, self._get_layout(subject, inner_html), text)

    # Workspace Created Email
    def send_workspace_created(self, to_email: str, workspace_name: str):
        subject = "Your Workspace is Ready! - ArborAI"
        inner_html = f"""
        <h1>Workspace Created Successfully</h1>
        <p>Your workspace <strong>{workspace_name}</strong> has been created and configured successfully.</p>
        <p>You can invite your team, customize your currency and regional formats, and start routing field jobs.</p>
        <div style="text-align: center;">
            <a href="{os.getenv('FRONTEND_URL', 'http://localhost:3000')}/dashboard" class="btn">Go to Dashboard</a>
        </div>
        """
        text = f"Your workspace {workspace_name} has been created successfully. Go to Dashboard: {os.getenv('FRONTEND_URL', 'http://localhost:3000')}/dashboard"
        self.send_raw_email(to_email, subject, self._get_layout(subject, inner_html), text)

email_service = EmailService()
