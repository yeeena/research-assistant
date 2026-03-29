import httpx
import xml.etree.ElementTree as ET
from typing import Optional
import logging
import re

from config import settings
from models import Paper
from services.normalize import normalize_doi, normalize_title, extract_year, normalize_authors, clean_abstract

logger = logging.getLogger(__name__)

ARXIV_NS = {"atom": "http://www.w3.org/2005/Atom"}


async def search_arxiv(
    query: str, limit: int, year_from: Optional[int] = None, year_to: Optional[int] = None
) -> list[Paper]:
    """
    MCP-ARXIV-000: Search arXiv using REST API (Atom feed).
    Note: arXiv doesn't natively support year filtering, so we filter post-fetch.
    """
    papers = []

    try:
        async with httpx.AsyncClient(timeout=settings.request_timeout) as client:
            params = {
                "search_query": f"all:{query}",
                "start": 0,
                "max_results": limit,
                "sortBy": "relevance",
                "sortOrder": "descending",
            }

            response = await client.get(settings.arxiv_base_url, params=params)
            response.raise_for_status()

            # Parse Atom XML
            root = ET.fromstring(response.content)
            entries = root.findall("atom:entry", ARXIV_NS)

            for entry in entries:
                # Extract arXiv ID from link
                id_elem = entry.find("atom:id", ARXIV_NS)
                if id_elem is None or not id_elem.text:
                    continue

                id_url = id_elem.text  # e.g., "http://arxiv.org/abs/2401.12345v1"
                # MCP-ARXIV-001: Extract arXiv ID properly (don't truncate, handle version suffix)
                raw_id = id_url.split("/abs/")[-1]
                # Remove version suffix (e.g., "v1" or "v2") but keep full ID
                arxiv_id = re.sub(r"v\d+$", "", raw_id)  # e.g., "2401.12345"

                # Extract fields
                title_elem = entry.find("atom:title", ARXIV_NS)
                title = title_elem.text.strip() if title_elem is not None else ""

                authors_elems = entry.findall("atom:author/atom:name", ARXIV_NS)
                authors = [a.text.strip() for a in authors_elems if a.text]

                published_elem = entry.find("atom:published", ARXIV_NS)
                year = extract_year(published_elem.text) if published_elem is not None else None

                summary_elem = entry.find("atom:summary", ARXIV_NS)
                abstract = clean_abstract(summary_elem.text) if summary_elem is not None else None

                # PDF URL
                pdf_url = f"https://arxiv.org/pdf/{arxiv_id}.pdf"
                url = f"https://arxiv.org/abs/{arxiv_id}"

                # Apply year filtering
                if year_from and year and year < year_from:
                    continue
                if year_to and year and year > year_to:
                    continue

                paper = Paper(
                    id=f"arxiv:{arxiv_id}",
                    title=title,
                    authors=authors,
                    year=year,
                    abstract=abstract,
                    source="arxiv",
                    url=url,
                    pdf_url=pdf_url,
                    is_open_access=True,
                )
                papers.append(paper)

    except Exception as e:
        logger.warning(f"arXiv search failed for query '{query}': {e}")

    return papers
