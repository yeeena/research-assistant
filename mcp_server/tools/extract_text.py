import logging
import asyncio
from pathlib import Path

from config import settings
from models import ExtractTextRequest, ExtractTextResponse
from services.normalize import safe_truncate

logger = logging.getLogger(__name__)


async def extract_text(req: ExtractTextRequest) -> ExtractTextResponse:
    """
    MCP-EXTRACT-001: Extract text from PDF file.
    Try PyMuPDF (fitz) first, then pdfplumber.
    Uses asyncio.to_thread to prevent blocking event loop.
    """
    try:
        # Validate path to prevent traversal (use is_relative_to for safety)
        requested_path = Path(req.file_path).resolve()
        papers_dir_resolved = settings.papers_dir.resolve()

        try:
            requested_path.is_relative_to(papers_dir_resolved)
        except ValueError:
            logger.error(f"MCP-EXTRACT-002: Path traversal attempt: {req.file_path}")
            raise ValueError(f"MCP-EXTRACT-002: Invalid file path (outside storage)")

        if not requested_path.exists():
            logger.error(f"MCP-EXTRACT-003: File not found: {req.file_path}")
            raise FileNotFoundError(f"MCP-EXTRACT-003: File not found: {req.file_path}")

        # Try PyMuPDF first (non-blocking via to_thread)
        text = await _extract_with_pymupdf(str(requested_path), req.max_chars)

        # Fallback to pdfplumber
        if text is None:
            text = await _extract_with_pdfplumber(str(requested_path), req.max_chars)

        if text is None:
            logger.error(f"MCP-EXTRACT-004: Both PyMuPDF and pdfplumber failed")
            raise RuntimeError("MCP-EXTRACT-004: Failed to extract text (both extractors failed)")

        # Truncate if necessary
        truncated = len(text) > req.max_chars
        if truncated:
            text = safe_truncate(text, req.max_chars)

        # Count pages (non-blocking)
        page_count = await _get_page_count(str(requested_path))

        logger.info(f"MCP-EXTRACT-000: Successfully extracted {len(text)} chars from {page_count} pages")
        return ExtractTextResponse(
            text=text,
            truncated=truncated,
            char_count=len(text),
            page_count=page_count,
        )

    except Exception as e:
        logger.error(f"MCP-EXTRACT-999: extract_text failed: {e}")
        raise


async def _extract_with_pymupdf(file_path: str, max_chars: int) -> str:
    """MCP-EXTRACT-005: Extract text using PyMuPDF (fitz) without blocking."""
    def _sync_extract():
        try:
            import fitz  # PyMuPDF

            doc = fitz.open(file_path)
            text_parts = []

            for page in doc:
                if sum(len(p) for p in text_parts) > max_chars:
                    break

                page_text = page.get_text()
                if page_text:
                    text_parts.append(page_text)

            doc.close()

            text = "\n".join(text_parts)
            return text if text.strip() else None

        except Exception as e:
            logger.warning(f"MCP-EXTRACT-006: PyMuPDF extraction failed: {e}")
            return None

    return await asyncio.to_thread(_sync_extract)


async def _extract_with_pdfplumber(file_path: str, max_chars: int) -> str:
    """MCP-EXTRACT-007: Extract text using pdfplumber (fallback) without blocking."""
    def _sync_extract():
        try:
            import pdfplumber

            text_parts = []

            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    if sum(len(p) for p in text_parts) > max_chars:
                        break

                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(page_text)

            text = "\n".join(text_parts)
            return text if text.strip() else None

        except Exception as e:
            logger.warning(f"MCP-EXTRACT-008: pdfplumber extraction failed: {e}")
            return None

    return await asyncio.to_thread(_sync_extract)


async def _get_page_count(file_path: str) -> int:
    """MCP-EXTRACT-009: Get page count from PDF without blocking."""
    def _sync_count():
        try:
            import fitz

            doc = fitz.open(file_path)
            count = len(doc)
            doc.close()
            return count
        except Exception:
            try:
                import pdfplumber

                with pdfplumber.open(file_path) as pdf:
                    return len(pdf.pages)
            except Exception:
                logger.warning(f"MCP-EXTRACT-010: Failed to get page count")
                return 0

    return await asyncio.to_thread(_sync_count)
