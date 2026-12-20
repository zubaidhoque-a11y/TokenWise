# Brevo email service (formerly Sendinblue)
import logging
from typing import Optional
from uuid import UUID
import httpx
from app.core.config import settings

logger = logging.getLogger(__name__)

BREVO_API_URL = "https://api.brevo.com/v3/smtp/email"


class EmailSendError(Exception):
    """Raised when email delivery fails."""


def _sanitize_error(text: Optional[str], secret: Optional[str]) -> str:
    """Redact the API key and truncate an error body before logging."""
    if not text:
        return ""
    if secret:
        text = text.replace(secret, "***")
    return text[:500]


class EmailService:
    """Service for sending transactional emails via Brevo."""

    def __init__(self) -> None:
        self.api_key = settings.BREVO_API_KEY
        self.from_email = settings.EMAIL_FROM
        self.from_name = settings.EMAIL_FROM_NAME

    def is_configured(self) -> bool:
        """Check if Brevo credentials are configured."""
        return bool(self.api_key and self.from_email)

    async def send_report_email(
        self,
        to_email: str,
        report_title: str,
        report_id: UUID,
        current_monthly_cost: float,
        optimized_monthly_cost: float,
        monthly_savings: float,
        annual_savings: float,
        savings_percentage: Optional[float],
        strategies: list[str],
        alternatives: list[dict],
        created_at: str,
        report_url: Optional[str] = None,
    ) -> bool:
        """Send an optimization report email via Brevo.

        Returns True if Brevo accepted the message (200/201/202).
        Raises EmailSendError on non-2xx responses, timeouts, or connection
        errors. The API key is never logged.
        """
        if not self.is_configured():
            raise EmailSendError("Brevo is not configured. Missing API key or sender email.")

        subject = f"Your TokenWise AI Cost Optimization Report: {report_title}"
        html_body = self._build_email_html(
            report_title=report_title,
            report_id=str(report_id),
            current_monthly_cost=current_monthly_cost,
            optimized_monthly_cost=optimized_monthly_cost,
            monthly_savings=monthly_savings,
            annual_savings=annual_savings,
            savings_percentage=savings_percentage,
            strategies=strategies,
            alternatives=alternatives,
            created_at=created_at,
            report_url=report_url,
        )

        payload = {
            "sender": {"name": self.from_name, "email": self.from_email},
            "to": [{"email": to_email}],
            "subject": subject,
            "htmlContent": html_body,
        }

        headers = {
            "api-key": self.api_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    BREVO_API_URL,
                    headers=headers,
                    json=payload,
                )

            if response.status_code in (200, 201, 202):
                return True

            safe_body = _sanitize_error(response.text, self.api_key)
            logger.error(
                "Brevo API error: status=%s body=%s",
                response.status_code,
                safe_body,
            )
            raise EmailSendError(
                f"Email delivery failed with status {response.status_code}"
            )

        except httpx.TimeoutException:
            logger.error("Brevo API request timed out")
            raise EmailSendError("Email delivery timed out")
        except httpx.RequestError as e:
            # Log only the exception type so headers/URLs are never leaked.
            logger.error("Brevo API request failed: %s", type(e).__name__)
            raise EmailSendError(f"Email delivery failed: {type(e).__name__}")

    def _build_email_html(
        self,
        report_title: str,
        report_id: str,
        current_monthly_cost: float,
        optimized_monthly_cost: float,
        monthly_savings: float,
        annual_savings: float,
        savings_percentage: Optional[float],
        strategies: list[str],
        alternatives: list[dict],
        created_at: str,
        report_url: Optional[str] = None,
    ) -> str:
        """Build the HTML email body."""
        savings_pct = f"{savings_percentage:.1f}%" if savings_percentage is not None else "N/A"

        strategies_html = ""
        if strategies:
            items = "".join(f"<li>{s}</li>" for s in strategies)
            strategies_html = f"<ul>{items}</ul>"

        alternatives_html = ""
        if alternatives:
            rows = ""
            for alt in alternatives[:3]:
                rows += (
                    f"<tr>"
                    f"<td>{alt.get('provider_id', '').title()} / {alt.get('model_id', '')}</td>"
                    f"<td>${alt.get('monthly_cost', 0):.2f}</td>"
                    f"<td>{alt.get('tier', '').title()}</td>"
                    f"</tr>"
                )
            alternatives_html = f"""
            <table>
                <tr><th>Alternative Model</th><th>Est. Monthly Cost</th><th>Tier</th></tr>
                {rows}
            </table>
            """

        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>TokenWise Report</title>
        </head>
        <body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
            <div style="background: linear-gradient(135deg, #3b82f6 0%, #1d4ed8 100%); color: white; padding: 30px; border-radius: 8px 8px 0 0; text-align: center;">
                <h1 style="margin: 0; font-size: 28px;">TokenWise</h1>
                <p style="margin: 10px 0 0; opacity: 0.9;">AI Cost Optimization Report</p>
            </div>
            <div style="background: #f8fafc; padding: 30px; border-radius: 0 0 8px 8px; border: 1px solid #e2e8f0;">
                <h2 style="color: #1e293b; margin-top: 0;">{report_title}</h2>
                <p style="color: #64748b; font-size: 14px;">
                    Report ID: <code>{report_id}</code><br>
                    Generated: {created_at}
                </p>
                {f'<p><a href="{report_url}" style="color: #2563eb; text-decoration: underline;">View your report</a></p>' if report_url else ''}

                <div style="background: white; border: 1px solid #e2e8f0; border-radius: 6px; padding: 20px; margin: 20px 0;">
                    <h3 style="color: #1e293b; margin-top: 0; font-size: 18px;">Cost Summary</h3>
                    <table style="width: 100%; border-collapse: collapse;">
                        <tr>
                            <td style="padding: 8px 0; border-bottom: 1px solid #e2e8f0;"><strong>Current Monthly Cost:</strong></td>
                            <td style="padding: 8px 0; border-bottom: 1px solid #e2e8f0; text-align: right;">${current_monthly_cost:.2f}</td>
                        </tr>
                        <tr>
                            <td style="padding: 8px 0; border-bottom: 1px solid #e2e8f0;"><strong>Optimized Monthly Cost:</strong></td>
                            <td style="padding: 8px 0; border-bottom: 1px solid #e2e8f0; text-align: right;">${optimized_monthly_cost:.2f}</td>
                        </tr>
                        <tr>
                            <td style="padding: 8px 0; border-bottom: 1px solid #e2e8f0;"><strong>Monthly Savings:</strong></td>
                            <td style="padding: 8px 0; border-bottom: 1px solid #e2e8f0; text-align: right; color: #10b981;"><strong>${monthly_savings:.2f}</strong></td>
                        </tr>
                        <tr>
                            <td style="padding: 8px 0; border-bottom: 1px solid #e2e8f0;"><strong>Annual Savings:</strong></td>
                            <td style="padding: 8px 0; text-align: right; color: #10b981;"><strong>${annual_savings:.2f}</strong></td>
                        </tr>
                        <tr>
                            <td style="padding: 8px 0;"><strong>Savings Percentage:</strong></td>
                            <td style="padding: 8px 0; text-align: right; color: #10b981;"><strong>{savings_pct}</strong></td>
                        </tr>
                    </table>
                </div>

                {f'''
                <div style="background: white; border: 1px solid #e2e8f0; border-radius: 6px; padding: 20px; margin: 20px 0;">
                    <h3 style="color: #1e293b; margin-top: 0; font-size: 18px;">Optimization Strategies</h3>
                    {strategies_html}
                </div>
                ''' if strategies_html else ''}

                {f'''
                <div style="background: white; border: 1px solid #e2e8f0; border-radius: 6px; padding: 20px; margin: 20px 0;">
                    <h3 style="color: #1e293b; margin-top: 0; font-size: 18px;">Recommended Alternative Models</h3>
                    {alternatives_html}
                </div>
                ''' if alternatives_html else ''}

                <div style="margin-top: 30px; padding-top: 20px; border-top: 1px solid #e2e8f0; color: #64748b; font-size: 12px; text-align: center;">
                    <p>This report was generated by TokenWise - AI Cost Optimization Platform.</p>
                    <p style="margin: 5px 0;">If you did not request this report, please ignore this email.</p>
                </div>
            </div>
        </body>
        </html>
        """


# Singleton instance
_email_service: Optional[EmailService] = None


def get_email_service() -> EmailService:
    """Get or create the email service singleton."""
    global _email_service
    if _email_service is None:
        _email_service = EmailService()
    return _email_service
