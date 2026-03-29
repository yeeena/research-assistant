import httpx
from typing import Optional
import logging

from config import settings
from models import Paper
from services.normalize import normalize_doi, extract_year

logger = logging.getLogger(__name__)


async def search_semantic_scholar(
    query: str, limit: int, year_from: Optional[int] = None, year_to: Optional[int] = None
) -> list[Paper]:
    """
    MCP-S2-000: Search Semantic Scholar API.
    Free tier: ~100 requests per 5 minutes.
    Returns gracefully on 429 (rate limit).
    """
    papers = []

    try:
        async with httpx.AsyncClient(timeout=settings.request_timeout) as client:
            # Build year filter
            year_filter = None
            if year_from and year_to:
                year_filter = f"{year_from}-{year_to}"
            elif year_from:
                year_filter = f"{year_from}-"
            elif year_to:
                year_filter = f"-{year_to}"

            params = {
                "query": query,
                "limit": min(limit, 100),
                "fields": "paperId,title,authors,year,externalIds,abstract,openAccessPdf,url,publicationDate",
            }

            if year_filter:
                params["year"] = year_filter

            api_url = f"{settings.semantic_scholar_base_url}/search"

            response = await client.get(api_url, params=params)

            # Handle rate limit gracefully
            if response.status_code == 429:
                logger.warning("Semantic Scholar rate limit exceeded, returning empty results")
                return []

            response.raise_for_status()

            data = response.json()
            items = data.get("data", [])

            for item in items:
                # Paper ID
                paper_id = item.get("paperId")
                if not paper_id:
                    continue

                title = item.get("title", "")
                abstract = item.get("abstract")

                # Authors
                authors_data = item.get("authors", [])
                authors = [a.get("name", "") for a in authors_data if a.get("name")]

                # Year
                year = item.get("year")
                if year and not isinstance(year, int):
                    year = extract_year(year)

                # DOI from externalIds
                external_ids = item.get("externalIds", {})
                doi = normalize_doi(external_ids.get("DOI"))

                # Open Access PDF
                oa_pdf = item.get("openAccessPdf", {})
                pdf_url = oa_pdf.get("url") if oa_pdf else None
                is_oa = pdf_url is not None

                # URL
                url = item.get("url")

                # Create Paper record
                paper = Paper(
                    id=f"s2:{paper_id}",
                    title=title,
                    authors=authors,
                    year=year,
                    doi=doi,
                    abstract=abstract,
                    source="semantic_scholar",
                    url=url,
                    pdf_url=pdf_url,
                    is_open_access=is_oa,
                )
                papers.append(paper)

    except httpx.HTTPStatusError as e:
        if e.response.status_code == 429:
            logger.warning("Semantic Scholar rate limit (429)")
        else:
            logger.warning(f"Semantic Scholar search failed for query '{query}': {e}")
    except Exception as e:
        logger.warning(f"Semantic Scholar search failed for query '{query}': {e}")

    return papers
