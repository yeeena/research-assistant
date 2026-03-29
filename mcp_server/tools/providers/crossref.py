import httpx
from typing import Optional
import logging

from config import settings
from models import Paper
from services.normalize import normalize_doi, extract_year, normalize_authors, clean_abstract

logger = logging.getLogger(__name__)


async def search_crossref(
    query: str, limit: int, year_from: Optional[int] = None, year_to: Optional[int] = None
) -> list[Paper]:
    """
    MCP-XREF-000: Search Crossref API for papers.
    Uses polite pool (mailto parameter required).
    """
    papers = []

    try:
        async with httpx.AsyncClient(timeout=settings.request_timeout) as client:
            params = {
                "query": query,
                "rows": min(limit, 100),  # Crossref max is 100 per page
                "sort": "relevance",
                "order": "desc",
                "select": "DOI,title,author,published,abstract,URL,link",
                "mailto": settings.mailto,  # Polite pool
            }

            if year_from:
                params["filter"] = f"from-pub-date:{year_from}-01-01"
            if year_to:
                if "filter" in params:
                    params["filter"] += f",until-pub-date:{year_to}-12-31"
                else:
                    params["filter"] = f"until-pub-date:{year_to}-12-31"

            response = await client.get(settings.crossref_base_url, params=params)
            response.raise_for_status()

            data = response.json()
            items = data.get("message", {}).get("items", [])

            for item in items:
                doi = normalize_doi(item.get("DOI"))
                if not doi:
                    continue

                title_list = item.get("title", [])
                title = title_list[0] if title_list else ""

                # Extract authors
                author_list = item.get("author", [])
                authors = []
                for auth in author_list:
                    given = auth.get("given", "")
                    family = auth.get("family", "")
                    if family:
                        authors.append(f"{given} {family}".strip())

                # Extract year from published date
                pub_date = item.get("published", {})
                year = extract_year(pub_date)

                # Abstract
                abstract = clean_abstract(item.get("abstract"))

                # URL
                url = item.get("URL")

                # Check for PDF link (Open Access indicator)
                is_oa = False
                pdf_url = None
                links = item.get("link", [])
                for link in links:
                    if link.get("content-type") == "application/pdf":
                        pdf_url = link.get("URL")
                        is_oa = True
                        break

                # Create Paper record
                paper = Paper(
                    id=f"crossref:{doi.replace('/', '_')}",
                    title=title,
                    authors=authors,
                    year=year,
                    doi=doi,
                    abstract=abstract,
                    source="crossref",
                    url=url,
                    pdf_url=pdf_url,
                    is_open_access=is_oa,
                )
                papers.append(paper)

    except Exception as e:
        logger.warning(f"Crossref search failed for query '{query}': {e}")

    return papers
