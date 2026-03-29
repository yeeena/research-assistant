import json
import hashlib
from pathlib import Path
from datetime import datetime, timedelta
from uuid import uuid4
from typing import Optional

from config import settings
from models import StoredPaper


def safe_filename(paper_id: str) -> str:
    """
    Convert paper_id to safe filename.
    Example: "arxiv:2401.12345" -> "arxiv_2401_12345.pdf"
    """
    # Replace colons and slashes with underscores
    safe = paper_id.replace(":", "_").replace("/", "_").replace(" ", "_")
    # Remove any remaining unsafe characters
    safe = "".join(c if c.isalnum() or c in "._-" else "_" for c in safe)
    # Remove path traversal attempts
    safe = safe.replace("..", "").lstrip("/")
    return f"{safe}.pdf"


def pdf_exists(filename: str) -> tuple[bool, Path]:
    """Check if PDF already exists in storage."""
    pdf_path = settings.papers_dir / filename
    return (pdf_path.exists(), pdf_path)


async def save_pdf(content: bytes, paper_id: str) -> StoredPaper:
    """
    Save PDF content to storage and return StoredPaper metadata.
    """
    filename = safe_filename(paper_id)
    pdf_path = settings.papers_dir / filename

    # Save the file
    pdf_path.write_bytes(content)

    # Return StoredPaper record
    return StoredPaper(
        id=str(uuid4()),
        paper_id=paper_id,
        filename=filename,
        file_path=str(pdf_path.relative_to(Path.cwd())),
        size=len(content),
        saved_at=datetime.utcnow().isoformat(),
    )


async def list_stored_papers() -> list[StoredPaper]:
    """List all stored PDF files."""
    papers = []

    for pdf_file in settings.papers_dir.glob("*.pdf"):
        stat = pdf_file.stat()
        papers.append(
            StoredPaper(
                id=str(uuid4()),
                paper_id=None,  # Can be inferred from filename if needed
                filename=pdf_file.name,
                file_path=str(pdf_file.relative_to(Path.cwd())),
                size=stat.st_size,
                saved_at=datetime.fromtimestamp(stat.st_mtime).isoformat(),
            )
        )

    return papers


async def delete_paper(filename: str) -> bool:
    """MCP-STORAGE-001: Delete a stored PDF file safely."""
    # Validate filename - simple check: must end with .pdf and contain no path separators
    if not filename.endswith(".pdf"):
        raise ValueError(f"MCP-STORAGE-002: Invalid filename (not .pdf): {filename}")

    if "/" in filename or "\\" in filename or ".." in filename:
        raise ValueError(f"MCP-STORAGE-003: Path traversal attempt: {filename}")

    pdf_path = settings.papers_dir / filename

    # Double-check path is within papers_dir
    try:
        pdf_path.resolve().is_relative_to(settings.papers_dir.resolve())
    except ValueError:
        raise ValueError(f"MCP-STORAGE-004: Path traversal attempt: {filename}")

    if pdf_path.exists():
        pdf_path.unlink()
        return True

    return False


def write_cache(key: str, data: dict) -> None:
    """Write data to cache as JSON."""
    cache_file = _cache_path(key)
    cache_entry = {"timestamp": datetime.utcnow().isoformat(), "data": data}
    cache_file.write_text(json.dumps(cache_entry, indent=2, ensure_ascii=False))


def read_cache(key: str, max_age_seconds: int = 3600) -> Optional[dict]:
    """Read data from cache if it exists and is not too old."""
    cache_file = _cache_path(key)

    if not cache_file.exists():
        return None

    try:
        cache_entry = json.loads(cache_file.read_text())
        timestamp_str = cache_entry.get("timestamp")

        if timestamp_str:
            timestamp = datetime.fromisoformat(timestamp_str)
            age = datetime.utcnow() - timestamp

            if age <= timedelta(seconds=max_age_seconds):
                return cache_entry.get("data")
    except (json.JSONDecodeError, KeyError, ValueError):
        pass

    return None


def _cache_path(key: str) -> Path:
    """Generate cache file path from cache key."""
    hash_hex = hashlib.md5(key.encode()).hexdigest()
    return settings.cache_dir / f"{hash_hex}.json"
