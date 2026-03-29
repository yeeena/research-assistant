import re
from typing import Any, Optional
from datetime import datetime


def normalize_doi(raw_doi: Optional[str]) -> Optional[str]:
    """Normalize DOI: strip URL prefix, lowercase, strip whitespace."""
    if not raw_doi:
        return None

    doi = str(raw_doi).strip()

    # Strip common DOI URL prefixes
    doi = re.sub(r"https?://(?:dx\.)?doi\.org/", "", doi, flags=re.IGNORECASE)
    doi = re.sub(r"^doi:\s*", "", doi, flags=re.IGNORECASE)

    doi = doi.lower().strip()
    return doi if doi else None


def normalize_title(title: str) -> str:
    """Normalize title for deduplication: lowercase, strip HTML, collapse whitespace."""
    if not title:
        return ""

    # Strip HTML/XML tags
    title = re.sub(r"<[^>]+>", "", title)
    # Lowercase
    title = title.lower()
    # Collapse multiple whitespace
    title = re.sub(r"\s+", " ", title)
    # Remove punctuation except hyphens
    title = re.sub(r"[^\w\s-]", "", title)
    return title.strip()


def normalize_authors(raw: Any) -> list[str]:
    """
    Normalize authors from various formats.
    Handles: [{"name": "X"}], ["X"], "X; Y", [{"given": "X", "family": "Y"}]
    """
    if not raw:
        return []

    authors = []

    # If string, split by semicolon
    if isinstance(raw, str):
        return [a.strip() for a in raw.split(";") if a.strip()]

    # If list of dicts (Crossref/arXiv format)
    if isinstance(raw, list):
        for author in raw:
            if isinstance(author, dict):
                # Try different field name patterns
                if "name" in author:
                    authors.append(author["name"])
                elif "given" in author and "family" in author:
                    authors.append(f"{author.get('given', '')} {author.get('family', '')}".strip())
                elif "literal" in author:
                    authors.append(author["literal"])
            elif isinstance(author, str):
                authors.append(author)

    return [a for a in authors if a]


def extract_year(raw: Any) -> Optional[int]:
    """
    Extract year from various formats.
    Handles: 2024, "2024", "2024-01-15", {"date-parts": [[2024, 1, 15]]}
    """
    if not raw:
        return None

    # If integer
    if isinstance(raw, int):
        if 1800 <= raw <= 2100:
            return raw
        return None

    # If string
    if isinstance(raw, str):
        # Try to extract first 4 consecutive digits
        match = re.search(r"\b(1\d{3}|2\d{3})\b", raw)
        if match:
            year = int(match.group(1))
            if 1800 <= year <= 2100:
                return year

    # If dict (Crossref format)
    if isinstance(raw, dict) and "date-parts" in raw:
        try:
            parts = raw["date-parts"]
            if isinstance(parts, list) and len(parts) > 0:
                year = parts[0][0] if isinstance(parts[0], list) else parts[0]
                if isinstance(year, int) and 1800 <= year <= 2100:
                    return year
        except (KeyError, IndexError, TypeError):
            pass

    return None


def safe_truncate(text: str, max_chars: int) -> str:
    """Truncate text at word boundary, not mid-word."""
    if len(text) <= max_chars:
        return text

    # Truncate and find the last space
    truncated = text[:max_chars]
    last_space = truncated.rfind(" ")

    if last_space > max_chars * 0.8:  # Only use last space if it's reasonably close
        return truncated[:last_space] + "..."

    return truncated + "..."


def clean_abstract(abstract: Optional[str]) -> Optional[str]:
    """Remove JATS/HTML tags from abstract."""
    if not abstract:
        return None

    # Remove JATS tags
    abstract = re.sub(r"<jats:[^>]+>", "", abstract)
    # Remove other HTML/XML tags
    abstract = re.sub(r"<[^>]+>", "", abstract)
    # Clean up whitespace
    abstract = re.sub(r"\s+", " ", abstract).strip()

    return abstract if abstract else None
