from difflib import SequenceMatcher
from typing import Optional

from models import Paper
from services.normalize import normalize_doi, normalize_title


def doi_key(paper: Paper) -> Optional[str]:
    """Extract normalized DOI for deduplication."""
    return normalize_doi(paper.doi)


def title_similarity(title_a: str, title_b: str) -> float:
    """
    Calculate similarity between two titles using difflib.
    Returns 0.0-1.0 where 1.0 is identical.
    """
    a_norm = normalize_title(title_a)
    b_norm = normalize_title(title_b)

    if not a_norm or not b_norm:
        return 0.0

    return SequenceMatcher(None, a_norm, b_norm).ratio()


def merge_papers(primary: Paper, duplicate: Paper) -> Paper:
    """
    Merge duplicate paper records.
    Keep primary's source and fields, fill in missing data from duplicate.
    """
    merged = primary.model_copy()

    # Fill in missing fields from duplicate
    if not merged.doi and duplicate.doi:
        merged.doi = duplicate.doi
    if not merged.abstract and duplicate.abstract:
        merged.abstract = duplicate.abstract
    if not merged.year and duplicate.year:
        merged.year = duplicate.year
    if not merged.pdf_url and duplicate.pdf_url:
        merged.pdf_url = duplicate.pdf_url
    if not merged.url and duplicate.url:
        merged.url = duplicate.url
    if duplicate.is_open_access and not merged.is_open_access:
        merged.is_open_access = duplicate.is_open_access

    return merged


def deduplicate(papers: list[Paper], title_similarity_threshold: float = 0.80) -> list[Paper]:
    """
    Deduplicate papers using DOI-first, then title similarity.

    Algorithm:
    1. Group by normalized DOI (definitive duplicates)
    2. For papers without DOI, compare normalized titles
    3. Keep arXiv papers as primary when merging
    4. Return deduplicated list preserving order of first occurrence
    """
    if not papers:
        return []

    # Phase 1: DOI-based deduplication
    doi_to_papers: dict[str, list[Paper]] = {}
    no_doi_papers: list[Paper] = []

    for paper in papers:
        doi = doi_key(paper)
        if doi:
            if doi not in doi_to_papers:
                doi_to_papers[doi] = []
            doi_to_papers[doi].append(paper)
        else:
            no_doi_papers.append(paper)

    # Merge papers with same DOI, prefer arXiv
    doi_deduped = []
    for papers_with_doi in doi_to_papers.values():
        # Sort by source: arXiv first (more authoritative for open access)
        papers_with_doi.sort(key=lambda p: (p.source != "arxiv", p.source))
        merged = papers_with_doi[0]
        for dup in papers_with_doi[1:]:
            merged = merge_papers(merged, dup)
        doi_deduped.append(merged)

    # Phase 2: Title-based deduplication for papers without DOI
    # Use a greedy approach: mark papers as "seen" when merged
    seen_indices = set()
    title_deduped = []

    for i, paper_a in enumerate(no_doi_papers):
        if i in seen_indices:
            continue

        # Find duplicates of this paper
        duplicates = [paper_a]
        for j, paper_b in enumerate(no_doi_papers[i + 1 :], start=i + 1):
            if j not in seen_indices:
                similarity = title_similarity(paper_a.title, paper_b.title)
                if similarity >= title_similarity_threshold:
                    duplicates.append(paper_b)
                    seen_indices.add(j)

        # Merge duplicates, prefer arXiv
        duplicates.sort(key=lambda p: (p.source != "arxiv", p.source))
        merged = duplicates[0]
        for dup in duplicates[1:]:
            merged = merge_papers(merged, dup)

        title_deduped.append(merged)

    # Combine DOI-based and title-based results
    result = doi_deduped + title_deduped

    return result
