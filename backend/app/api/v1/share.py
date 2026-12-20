# Open Graph preview pages for public shareable reports
from io import BytesIO

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import HTMLResponse, Response
from PIL import Image, ImageDraw
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.config import settings
from app.services import reports as report_service

router = APIRouter()


def _html_escape(text: str) -> str:
    """Escape HTML special characters to prevent XSS in meta tag content."""
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&#x27;")
    )


def _fit_text(draw: ImageDraw.ImageDraw, text: str, max_width: int, max_font_size: int, min_font_size: int = 20) -> int:
    """Find the largest font size that fits text within max_width using the default bitmap font."""
    for size in range(max_font_size, min_font_size - 1, -1):
        bbox = draw.textbbox((0, 0), text, font_size=size)
        if bbox[2] - bbox[0] <= max_width:
            return size
    return min_font_size


def _build_og_html(
    *,
    token: str,
    title: str,
    description: str,
    image_url: str,
    page_url: str,
) -> str:
    """Build an HTML document with Open Graph and Twitter meta tags.

    Social-media crawlers read these tags from the initial HTML response.
    Real users are client-side redirected to the frontend SPA at /shared/:token.
    """
    escaped_title = _html_escape(title)
    escaped_description = _html_escape(description)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{escaped_title} | TokenWise</title>

    <!-- Open Graph -->
    <meta property="og:type" content="website">
    <meta property="og:url" content="{page_url}">
    <meta property="og:title" content="{escaped_title}">
    <meta property="og:description" content="{escaped_description}">
    <meta property="og:image" content="{image_url}">

    <!-- Twitter -->
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:title" content="{escaped_title}">
    <meta name="twitter:description" content="{escaped_description}">
    <meta name="twitter:image" content="{image_url}">

    <!-- Fallback meta refresh redirect for users -->
    <meta http-equiv="refresh" content="0; url=/shared/{token}">

    <script>
    // Client-side redirect to the frontend SPA for real users.
    // Social crawlers read the meta tags above and do not follow this redirect.
    (function() {{
        var target = window.location.origin + "/shared/{token}";
        window.location.replace(target);
    }})();
    </script>
</head>
<body>
    <p>Redirecting to <a href="/shared/{token}">{escaped_title}</a> on TokenWise...</p>
</body>
</html>"""


def _build_png_image(
    *,
    title: str,
    savings: str,
    width: int = 1200,
    height: int = 630,
) -> bytes:
    """Build a branded PNG preview image for a public report.

    Contains only public information: report title and savings.
    No internal IDs, emails, or private workload data.
    Returns PNG-encoded bytes.
    """
    # Colors
    BG_START = (15, 23, 42)      # slate-900
    BG_END = (30, 41, 59)        # slate-800
    ACCENT_GREEN = (16, 185, 129)  # emerald-500
    ACCENT_BLUE = (59, 130, 246)   # blue-500
    TEXT_WHITE = (255, 255, 255)
    TEXT_MUTED = (148, 163, 184)   # slate-400

    img = Image.new("RGB", (width, height), BG_START)
    draw = ImageDraw.Draw(img)

    # Vertical gradient background
    for y in range(height):
        t = y / height
        r = int(BG_START[0] + (BG_END[0] - BG_START[0]) * t)
        g = int(BG_START[1] + (BG_END[1] - BG_START[1]) * t)
        b = int(BG_START[2] + (BG_END[2] - BG_START[2]) * t)
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    # Decorative accent circles
    draw.ellipse(
        [width * 0.88, height * 0.06, width * 0.96, height * 0.14],
        fill=ACCENT_GREEN,
    )
    draw.ellipse(
        [width * 0.04, height * 0.82, width * 0.10, height * 0.90],
        fill=ACCENT_BLUE,
    )

    margin = int(width * 0.08)

    # TokenWise brand text
    draw.text((margin, int(height * 0.13)), "TokenWise", fill=TEXT_WHITE, font_size=40)
    draw.text((margin, int(height * 0.20)), "AI Cost Optimization Report", fill=TEXT_MUTED, font_size=20)

    # Report title with auto-scaling
    title_font_size = _fit_text(draw, title, int(width * 0.82), 44)
    title_y = int(height * 0.42)
    draw.text((margin, title_y), title, fill=TEXT_WHITE, font_size=title_font_size)

    # Savings badge
    savings_label = f"{savings} monthly savings"
    badge_font_size = _fit_text(draw, savings_label, int(width * 0.30), 32)
    badge_width = draw.textbbox((0, 0), savings_label, font_size=badge_font_size)[2]
    badge_height = int(height * 0.07)
    badge_x = margin
    badge_y = title_y + int(height * 0.14)

    draw.rounded_rectangle(
        [badge_x, badge_y, badge_x + badge_width + int(width * 0.04), badge_y + badge_height],
        radius=8,
        fill=ACCENT_GREEN,
    )
    draw.text(
        (badge_x + int(width * 0.02), badge_y + badge_height // 2 - badge_font_size // 3),
        savings_label,
        fill=TEXT_WHITE,
        font_size=badge_font_size,
    )

    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@router.get(
    "/share/{token}",
    response_class=HTMLResponse,
    responses={
        404: {"description": "Report not found or not publicly accessible"},
    },
)
async def share_preview_page(
    token: str,
    session: AsyncSession = Depends(get_db),
) -> HTMLResponse:
    """Serve a crawler-readable Open Graph preview page for a public report.

    Returns HTML with og:title, og:description, og:image, og:url, og:type,
    twitter:card, twitter:title, twitter:description, and twitter:image meta tags.

    Real users are client-side redirected to the frontend SPA at /shared/:token.
    Social-media crawlers read the meta tags from the initial HTML response.
    Returns 404 for invalid, revoked, or private report tokens.
    """
    report = await report_service.get_report_by_public_token(
        session=session, token=token
    )
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found or not publicly accessible",
        )

    savings_amount = report.monthly_savings
    savings_label = f"${savings_amount:,.2f}/mo"
    description = f"Optimize your AI costs. Save {savings_label} with TokenWise."
    image_url = f"{settings.PUBLIC_BASE_URL}/share/{token}/image"
    page_url = f"{settings.PUBLIC_BASE_URL}/shared/{token}"

    html = _build_og_html(
        token=token,
        title=report.title,
        description=description,
        image_url=image_url,
        page_url=page_url,
    )
    return HTMLResponse(content=html)


@router.get(
    "/share/{token}/image",
    responses={
        404: {"description": "Report not found or not publicly accessible"},
    },
)
async def share_preview_image(
    token: str,
    session: AsyncSession = Depends(get_db),
) -> Response:
    """Serve a branded PNG preview image for a public report.

    Returns image/png with TokenWise branding, report title, and savings.
    Returns 404 for invalid, revoked, or private report tokens.
    """
    report = await report_service.get_report_by_public_token(
        session=session, token=token
    )
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found or not publicly accessible",
        )

    savings_amount = report.monthly_savings
    savings_label = f"${savings_amount:,.2f}/mo"

    png = _build_png_image(
        title=report.title,
        savings=savings_label,
    )
    return Response(content=png, media_type="image/png")
