import httpx
import xml.etree.ElementTree as ET
import logging
from typing import Optional

from config import settings
from models import Paper, GetPaperDetailsRequest
from services.normalize import normalize_doi, clean_abstract, extract_year
from tools.providers.arxiv import ARXIV_NS

logger = logging.getLogger(__name__)


async def get_paper_details(req: GetPaperDetailsRequest) -> Paper:
    """
    Get detailed metadata for a specific paper.
    Supports:
    - arXiv ID lookup
    - DOI lookup (Crossref)
    - Semantic Scholar ID lookup
    """

    # If paper_id is provided, determine source and fetch details
    if req.paper_id:
        if req.paper_id.startswith("arxiv:"):
            return await _get_arxiv_details(req.paper_id)
        elif req.paper_id.startswith("s2:"):
            return await _get_semantic_scholar_details(req.paper_id)
        elif req.paper_id.startswith("crossref:"):
            return await _get_crossref_details(req.paper_id)

    # If DOI is provided, fetch from Crossref
    if req.doi:
        return await _get_crossref_by_doi(req.doi)

    raise ValueError("Unable to determine paper source")


async def _get_arxiv_details(paper_id: str) -> Paper:
    """Get details from arXiv by ID."""
    # Extract arXiv ID: "arxiv:2401.12345" -> "2401.12345"
    arxiv_id = paper_id.split(":")[-1]

    try:
        async with httpx.AsyncClient(timeout=settings.request_timeout) as client:
            params = {"id_list": arxiv_id, "max_results": 1}
            response = await client.get(settings.arxiv_base_url, params=params)
            response.raise_for_status()

            root = ET.fromstring(response.content)
            entry = root.find("atom:entry", ARXIV_NS)

            if entry is None:
                raise ValueError(f"Paper not found: {arxiv_id}")

            # Parse fields
            title_elem = entry.find("atom:title", ARXIV_NS)
            title = title_elem.text.strip() if title_elem is not None else ""

            authors_elems = entry.findall("atom:author/atom:name", ARXIV_NS)
            authors = [a.text.strip() for a in authors_elems if a.text]

            published_elem = entry.find("atom:published", ARXIV_NS)
            year = extract_year(published_elem.text) if published_elem is not None else None

            summary_elem = entry.find("atom:summary", ARXIV_NS)
            abstract = clean_abstract(summary_elem.text) if summary_elem is not None else None

            url = f"https://arxiv.org/abs/{arxiv_id}"
            pdf_url = f"https://arxiv.org/pdf/{arxiv_id}.pdf"

            return Paper(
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
    except Exception as e:
        logger.error(f"Failed to get arXiv details for {arxiv_id}: {e}")
        raise


async def _get_crossref_by_doi(doi: str) -> Paper:
    """Get details from Crossref by DOI."""
    normalized_doi = normalize_doi(doi)
    if not normalized_doi:
        raise ValueError(f"Invalid DOI: {doi}")

    try:
        async with httpx.AsyncClient(timeout=settings.request_timeout) as client:
            url = f"{settings.crossref_base_url}/{normalized_doi}"
            params = {
                "select": "DOI,title,author,published,abstract,URL,link",
                "mailto": settings.mailto,
            }

            response = await client.get(url, params=params)
            response.raise_for_status()

            data = response.json()
            item = data.get("message", {})

            title_list = item.get("title", [])
            title = title_list[0] if title_list else ""

            author_list = item.get("author", [])
            authors = []
            for auth in author_list:
                given = auth.get("given", "")
                family = auth.get("family", "")
                if family:
                    authors.append(f"{given} {family}".strip())

            pub_date = item.get("published", {})
            year = extract_year(pub_date)

            abstract = clean_abstract(item.get("abstract"))

            url = item.get("URL")

            # Check for PDF link
            is_oa = False
            pdf_url = None
            links = item.get("link", [])
            for link in links:
                if link.get("content-type") == "application/pdf":
                    pdf_url = link.get("URL")
                    is_oa = True
                    break

            return Paper(
                id=f"crossref:{normalized_doi.replace('/', '_')}",
                title=title,
                authors=authors,
                year=year,
                doi=normalized_doi,
                abstract=abstract,
                source="crossref",
                url=url,
                pdf_url=pdf_url,
                is_open_access=is_oa,
            )
    except Exception as e:
        logger.error(f"Failed to get Crossref details for {doi}: {e}")
        raise


async def _get_semantic_scholar_details(paper_id: str) -> Paper:
    """Get details from Semantic Scholar by ID."""
    s2_id = paper_id.split(":")[-1]

    try:
        async with httpx.AsyncClient(timeout=settings.request_timeout) as client:
            url = f"{settings.semantic_scholar_base_url}/{s2_id}"
            params = {
                "fields": "paperId,title,authors,year,externalIds,abstract,openAccessPdf,url,publicationDate,venue,citationCount"
            }

            response = await client.get(url, params=params)
            response.raise_for_status()

            item = response.json()

            title = item.get("title", "")
            authors_data = item.get("authors", [])
            authors = [a.get("name", "") for a in authors_data if a.get("name")]

            year = item.get("year")
            abstract = item.get("abstract")

            external_ids = item.get("externalIds", {})
            doi = normalize_doi(external_ids.get("DOI"))

            oa_pdf = item.get("openAccessPdf", {})
            pdf_url = oa_pdf.get("url") if oa_pdf else None
            is_oa = pdf_url is not None

            url = item.get("url")

            return Paper(
                id=f"s2:{s2_id}",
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
    except Exception as e:
        logger.error(f"Failed to get Semantic Scholar details for {paper_id}: {e}")
        raise


async def _get_crossref_details(paper_id: str) -> Paper:
    """MCP-DETAILS-010: Get details from Crossref using the paper ID format."""
    # Extract DOI from paper_id: "crossref:10_1000_xyz123" -> "10.1000/xyz123"
    # Note: Due to how DOIs are encoded in IDs, we need to handle the conversion carefully
    doi_part = paper_id.split(":", 1)[-1]
    # Reverse the encoding: replace first underscore with /, rest stays
    doi = doi_part.replace("_", "/", 1)
    return await _get_crossref_by_doi(doi)
