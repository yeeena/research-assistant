import asyncio
import logging

from models import SearchPapersRequest, SearchPapersResponse, Paper
from services.dedupe import deduplicate
from services.storage import write_cache, read_cache
from tools.providers.arxiv import search_arxiv
from tools.providers.crossref import search_crossref
from tools.providers.semantic_scholar import search_semantic_scholar

logger = logging.getLogger(__name__)


async def search_papers(req: SearchPapersRequest) -> SearchPapersResponse:
    """
    MCP-SEARCH-001: Search multiple paper sources concurrently.
    Deduplicate and cache results.
    """
    try:
        # Generate cache key
        cache_key = f"{req.query}|{','.join(sorted(req.sources))}|{req.year_from}|{req.year_to}|{req.limit}"

        # Try to read from cache
        cached = read_cache(cache_key, max_age_seconds=3600)
        if cached:
            try:
                papers = [Paper(**p) for p in cached]
                logger.info(f"MCP-SEARCH-002: Cache hit for '{req.query}' - {len(papers)} papers")
                return SearchPapersResponse(papers=papers, total=len(papers))
            except Exception as e:
                logger.warning(f"MCP-SEARCH-003: Cache deserialization failed: {e}")

        # Prepare search tasks based on requested sources
        tasks = []

        if "arxiv" in req.sources:
            tasks.append(search_arxiv(req.query, req.limit, req.year_from, req.year_to))

        if "crossref" in req.sources:
            tasks.append(search_crossref(req.query, req.limit, req.year_from, req.year_to))

        if "semantic_scholar" in req.sources:
            tasks.append(search_semantic_scholar(req.query, req.limit, req.year_from, req.year_to))

        # Run searches concurrently, allow some failures
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Flatten results, ignoring exceptions
        all_papers = []
        for result in results:
            if isinstance(result, Exception):
                logger.warning(f"MCP-SEARCH-004: Provider search failed: {result}")
            elif isinstance(result, list):
                all_papers.extend(result)

        # Deduplicate (80% title similarity threshold)
        deduped = deduplicate(all_papers, title_similarity_threshold=0.80)

        # Cache the results
        cache_data = [p.model_dump() for p in deduped]
        write_cache(cache_key, cache_data)

        logger.info(f"MCP-SEARCH-000: Found {len(deduped)} unique papers for '{req.query}'")
        response = SearchPapersResponse(papers=deduped, total=len(deduped))
        return response

    except Exception as e:
        logger.error(f"MCP-SEARCH-999: Search failed: {e}")
        raise
