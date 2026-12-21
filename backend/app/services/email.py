# Brevo email service (formerly Sendinblue)
import logging
from datetime import datetime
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


def _format_date(date_str: str) -> str:
    """Format an ISO date string into a human-readable format (e.g. December 21, 2026)."""
    if not date_str:
        return "N/A"
    try:
        dt = datetime.fromisoformat(date_str)
        return dt.strftime("%B %d, %Y")
    except (ValueError, TypeError):
        return date_str


def _tier_label(tier: str) -> str:
    """Standardize model tier labels for display."""
    labels = {
        "frontier": "Frontier",
        "mid": "Mid-tier",
        "economical": "Economical",
    }
    return labels.get(tier.lower(), tier.capitalize() if tier else "N/A")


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
        strategies: list[dict],
        alternatives: list[dict],
        created_at: str,
        recommended_model: Optional[str] = None,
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
            recommended_model=recommended_model,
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
        strategies: list[dict],
        alternatives: list[dict],
        created_at: str,
        recommended_model: Optional[str] = None,
        report_url: Optional[str] = None,
    ) -> str:
        """Build the HTML email body."""
        savings_pct = f"{savings_percentage:.1f}%" if savings_percentage is not None else "N/A"
        formatted_date = _format_date(created_at)

        # Build savings breakdown table from strategies
        savings_rows = ""
        if strategies:
            for s in strategies:
                name = s.get("name", "Strategy") if isinstance(s, dict) else str(s)
                savings = s.get("monthly_savings", 0) if isinstance(s, dict) else 0
                savings_value = float(savings)
                # Preserve sign: positive savings = cost reduction ($X.XX),
                # negative savings = genuine cost increase (-$X.XX)
                savings_display = (
                    f"${savings_value:.2f}" if savings_value >= 0 else f"-${abs(savings_value):.2f}"
                )
                savings_rows += (
                    f"<tr>"
                    f"<td style='padding: 6px 0; border-bottom: 1px solid #e2e8f0;'>{name}</td>"
                    f"<td style='padding: 6px 0; border-bottom: 1px solid #e2e8f0; text-align: right;'>{savings_display}</td>"
                    f"</tr>"
                )
            total_savings_display = (
                f"${monthly_savings:.2f}" if monthly_savings >= 0 else f"-${abs(monthly_savings):.2f}"
            )
            savings_rows += (
                f"<tr>"
                f"<td style='padding: 6px 0; border-top: 2px solid #1e293b; font-weight: 600;'>Total Monthly Savings</td>"
                f"<td style='padding: 6px 0; border-top: 2px solid #1e293b; font-weight: 600; text-align: right; color: #10b981;'>{total_savings_display}</td>"
                f"</tr>"
            )

        alternatives_html = ""
        if alternatives:
            rows = ""
            for alt in alternatives[:3]:
                tier = _tier_label(alt.get("tier", ""))
                rows += (
                    f"<tr>"
                    f"<td style='padding: 8px 0; border-bottom: 1px solid #e2e8f0;'>{alt.get('provider_id', '').title()} / {alt.get('model_id', '')}</td>"
                    f"<td style='padding: 8px 0; border-bottom: 1px solid #e2e8f0; text-align: right;'>${float(alt.get('monthly_cost', 0) or 0):.2f}</td>"
                    f"<td style='padding: 8px 0; border-bottom: 1px solid #e2e8f0;'>{tier}</td>"
                    f"</tr>"
                )
            alternatives_html = f"""
            <table style='width: 100%; border-collapse: collapse; margin-top: 12px;'>
                <tr>
                    <th style='text-align: left; padding: 8px 0; border-bottom: 2px solid #1e293b;'>Alternative Model</th>
                    <th style='text-align: right; padding: 8px 0; border-bottom: 2px solid #1e293b;'>Est. Model Cost (Baseline)</th>
                    <th style='text-align: left; padding: 8px 0; border-bottom: 2px solid #1e293b;'>Tier</th>
                </tr>
                {rows}
            </table>
            <p style='font-size: 12px; color: #64748b; margin-top: 8px;'>
                Baseline pricing reflects model costs before routing, caching,
                batch, and committed capacity strategies are applied. Final
                optimized cost may be lower.
            </p>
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
                <h2 style="color: #1e293b; margin-top: 0; font-size: 24px;">{report_title}</h2>
                <p style="color: #64748b; font-size: 14px; margin: 8px 0;">
                    Report ID: <code style="background: #e2e8f0; padding: 2px 6px; border-radius: 4px;">{report_id}</code><br>
                    Generated: {formatted_date}
                </p>
                {f'<p style="margin: 16px 0;"><a href="{report_url}" style="color: #2563eb; text-decoration: underline; font-weight: 500;">View your report online</a></p>' if report_url else ''}

                {f'''
                <div style="background: white; border: 1px solid #e2e8f0; border-radius: 6px; padding: 20px; margin: 20px 0;">
                    <h3 style="color: #1e293b; margin-top: 0; font-size: 18px;">Recommended Model</h3>
                    <p style="color: #475569; font-size: 15px; margin: 8px 0;">
                        <strong>{recommended_model}</strong>
                    </p>
                    <p style="color: #64748b; font-size: 13px; margin: 4px 0;">
                        This model was selected as the most cost-effective option that meets your quality requirements.
                    </p>
                </div>
                ''' if recommended_model else ''}

                <div style="background: white; border: 1px solid #e2e8f0; border-radius: 6px; padding: 20px; margin: 20px 0;">
                    <h3 style="color: #1e293b; margin-top: 0; font-size: 18px;">Cost Summary</h3>
                    <table style="width: 100%; border-collapse: collapse;">
                        <tr>
                            <td style="padding: 10px 0; border-bottom: 1px solid #e2e8f0;"><strong>Current Monthly Cost:</strong></td>
                            <td style="padding: 10px 0; border-bottom: 1px solid #e2e8f0; text-align: right;">${current_monthly_cost:.2f}</td>
                        </tr>
                        <tr>
                            <td style="padding: 10px 0; border-bottom: 1px solid #e2e8f0;"><strong>Optimized Monthly Cost:</strong></td>
                            <td style="padding: 10px 0; border-bottom: 1px solid #e2e8f0; text-align: right;">${optimized_monthly_cost:.2f}</td>
                        </tr>
                        <tr>
                            <td style="padding: 10px 0; border-bottom: 1px solid #e2e8f0;"><strong>Monthly Savings:</strong></td>
                            <td style="padding: 10px 0; border-bottom: 1px solid #e2e8f0; text-align: right; color: #10b981;"><strong>${monthly_savings:.2f}</strong></td>
                        </tr>
                        <tr>
                            <td style="padding: 10px 0; border-bottom: 1px solid #e2e8f0;"><strong>Annual Savings:</strong></td>
                            <td style="padding: 10px 0; text-align: right; color: #10b981;"><strong>${annual_savings:.2f}</strong></td>
                        </tr>
                        <tr>
                            <td style="padding: 10px 0;"><strong>Savings Percentage:</strong></td>
                            <td style="padding: 10px 0; text-align: right; color: #10b981;"><strong>{savings_pct}</strong></td>
                        </tr>
                    </table>
                </div>

                {f'''
                <div style="background: white; border: 1px solid #e2e8f0; border-radius: 6px; padding: 20px; margin: 20px 0;">
                    <h3 style="color: #1e293b; margin-top: 0; font-size: 18px;">Savings Breakdown by Strategy</h3>
                    <table style="width: 100%; border-collapse: collapse;">
                        <tr>
                            <th style="text-align: left; padding: 10px 0; border-bottom: 2px solid #1e293b;">Strategy</th>
                            <th style="text-align: right; padding: 10px 0; border-bottom: 2px solid #1e293b;">Monthly Savings</th>
                        </tr>
                        {savings_rows}
                    </table>
                </div>
                ''' if savings_rows else ''}

                {f'''
                <div style="background: white; border: 1px solid #e2e8f0; border-radius: 6px; padding: 20px; margin: 20px 0;">
                    <h3 style="color: #1e293b; margin-top: 0; font-size: 18px;">Optimization Strategies</h3>
                    <ul style="margin: 8px 0; padding-left: 20px;">
                        {"".join(f"<li style='margin-bottom: 6px;'>{s.get('name', 'Strategy') if isinstance(s, dict) else str(s)}</li>" for s in strategies)}
                    </ul>
                </div>
                ''' if strategies else ''}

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

                <div style="margin-top: 20px; padding: 15px; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px; font-size: 11px; color: #64748b;">
                    <p style="margin: 0 0 8px 0; font-weight: 600; color: #334155;">Important Assumptions &amp; Disclosures:</p>
                    <ul style="margin: 0; padding-left: 15px;">
                        <li><strong>Committed Capacity:</strong> Reflects an assumed 20% discount for committed usage. This is a modeling assumption, not a verified provider discount. Actual discounts vary by provider and contract terms.</li>
                        <li><strong>Prompt Caching:</strong> Assumes an 80% cache-read / 20% cache-write split. This is a general modeling assumption; prompt caching was not applied to this particular workload because the selected model does not support it.</li>
                        <li><strong>Model Routing:</strong> Traffic split based on quality requirement (30% for "Good enough is fine", 50% for "Cheapest that works"). Actual distribution may vary.</li>
                        <li><strong>Alternative Model Prices:</strong> Reflect baseline pricing before additional optimization strategies are applied.</li>
                    </ul>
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
