import httpx
import logging
from urllib.parse import urlparse
from typing import Optional

from config import settings
from models import FetchPdfRequest, FetchPdfResponse
from services.storage import save_pdf, pdf_exists, safe_filename
from services.normalize import normalize_doi

logger = logging.getLogger(__name__)

# Known disallowed domains/mirrors
DISALLOWED_DOMAINS = {
    "sci-hub",
    "libgen",
    "scihub",
    "b-ok",
    "booksc",
}


async def fetch_pdf(req: FetchPdfRequest) -> FetchPdfResponse:
    """
    MCP-PDF-001: Fetch PDF from legal sources only.
    Priority:
    1. arXiv PDF
    2. Open Access pdf_url
    3. Not available
    """
    try:
        # Priority 1: arXiv
        if req.paper_id and req.paper_id.startswith("arxiv:"):
            arxiv_id = req.paper_id.split(":")[-1]
            pdf_url = f"https://arxiv.org/pdf/{arxiv_id}.pdf"
            return await _download_pdf(pdf_url, req.paper_id)

        # Priority 2: Explicit pdf_url (if safe)
        if req.pdf_url:
            if _is_url_safe(req.pdf_url):
                paper_id = req.paper_id or req.doi
                if not paper_id:
                    return FetchPdfResponse(
                        success=False,
                        reason="MCP-PDF-002: No paper_id or doi provided",
                    )
                return await _download_pdf(req.pdf_url, paper_id)

        # Priority 3: Not available
        logger.warning("MCP-PDF-003: No open-access PDF available")
        return FetchPdfResponse(
            success=False,
            reason="No open-access PDF available",
        )
    except Exception as e:
        logger.error(f"MCP-PDF-999: fetch_pdf failed: {e}")
        raise


async def _download_pdf(pdf_url: str, paper_id: Optional[str]) -> FetchPdfResponse:
    """MCP-PDF-004: Download PDF from URL and save to storage."""

    try:
        if not paper_id:
            return FetchPdfResponse(
                success=False,
                reason="MCP-PDF-005: No paper_id for filename generation",
            )

        # Check if already exists
        filename = safe_filename(paper_id)
        exists, _ = pdf_exists(filename)
        if exists:
            logger.info(f"MCP-PDF-006: PDF already cached: {filename}")
            return FetchPdfResponse(
                success=True,
                filename=filename,
                file_path=str(settings.papers_dir / filename),
                reason="Already cached",
            )

        # Download with streaming and size limit
        async with httpx.AsyncClient(
            timeout=settings.request_timeout,
            follow_redirects=True,
            limits=httpx.Limits(max_redirects=3),
        ) as client:
            response = await client.get(pdf_url)
            response.raise_for_status()

            # Verify content-type
            content_type = response.headers.get("content-type", "").lower()
            if "pdf" not in content_type and "application/octet-stream" not in content_type:
                return FetchPdfResponse(
                    success=False,
                    reason="MCP-PDF-007: Content is not a PDF",
                )

            # Check size
            content = response.content
            if len(content) > settings.max_pdf_size_mb * 1024 * 1024:
                return FetchPdfResponse(
                    success=False,
                    reason=f"MCP-PDF-008: PDF exceeds {settings.max_pdf_size_mb}MB limit",
                )

            # Save to storage
            stored = await save_pdf(content, paper_id)

            logger.info(f"MCP-PDF-000: PDF downloaded successfully: {stored.filename}")
            return FetchPdfResponse(
                success=True,
                filename=stored.filename,
                file_path=stored.file_path,
                size=stored.size,
                content_type="application/pdf",
            )

    except httpx.HTTPError as e:
        logger.warning(f"MCP-PDF-010: HTTP error downloading PDF from {pdf_url}: {e}")
        return FetchPdfResponse(
            success=False,
            reason=f"MCP-PDF-010: Download failed: {str(e)[:100]}",
        )
    except Exception as e:
        logger.error(f"MCP-PDF-999: Unexpected error downloading PDF: {e}")
        raise


def _is_url_safe(url: str) -> bool:
    """MCP-PDF-011: Check if URL is from a safe, legal source."""

    try:
        parsed = urlparse(url)
        domain = parsed.netloc.lower()

        # Check against disallowed domains
        for disallowed in DISALLOWED_DOMAINS:
            if disallowed in domain:
                logger.warning(f"MCP-PDF-012: Blocked disallowed domain: {domain}")
                return False

        # Only allow https
        if parsed.scheme != "https":
            logger.warning(f"MCP-PDF-013: Non-HTTPS URL: {url}")
            return False

        # Whitelist known safe domains
        safe_domains = {
            "arxiv.org",
            "researchgate.net",
            "semanticscholar.org",
            "doi.org",
        }

        for safe in safe_domains:
            if domain.endswith(safe):
                return True

        return False

    except Exception as e:
        logger.warning(f"MCP-PDF-014: Error parsing URL: {url}, {e}")
        return False
