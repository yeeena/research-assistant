import logging
import uvicorn
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from config import settings
from models import (
    SearchPapersRequest,
    SearchPapersResponse,
    GetPaperDetailsRequest,
    FetchPdfRequest,
    FetchPdfResponse,
    ExtractTextRequest,
    ExtractTextResponse,
    AnalyzePaperRequest,
    AnalyzePaperResponse,
    StoredPapersResponse,
    ErrorResponse,
    Paper,
)
from tools.search_papers import search_papers
from tools.get_paper_details import get_paper_details
from tools.fetch_pdf import fetch_pdf
from tools.extract_text import extract_text
from tools.analyze_paper import analyze_paper
from services.storage import list_stored_papers, delete_paper

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    logger.info(f"Starting MCP Server on port {settings.mcp_server_port}")
    logger.info(f"Storage: {settings.storage_base_path}")
    yield
    logger.info("Shutting down MCP Server")


app = FastAPI(
    title="Research Paper Assistant MCP Server",
    description="MCP-style tools for academic paper search and analysis",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware for Next.js dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": str(exc) if settings.mcp_server_host == "0.0.0.0" else None,
        },
    )


# ============================================================================
# Health Check
# ============================================================================


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok", "service": "mcp-server"}


# ============================================================================
# MCP Tools
# ============================================================================


@app.post("/tools/search_papers", response_model=SearchPapersResponse)
async def tool_search_papers(req: SearchPapersRequest) -> SearchPapersResponse:
    """Search papers from multiple sources."""
    try:
        result = await search_papers(req)
        return result
    except Exception as e:
        logger.error(f"search_papers failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/tools/get_paper_details", response_model=Paper)
async def tool_get_paper_details(req: GetPaperDetailsRequest) -> Paper:
    """Get detailed metadata for a paper."""
    try:
        result = await get_paper_details(req)
        return result
    except Exception as e:
        logger.error(f"get_paper_details failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/tools/fetch_pdf", response_model=FetchPdfResponse)
async def tool_fetch_pdf(req: FetchPdfRequest) -> FetchPdfResponse:
    """Download a paper's PDF."""
    try:
        result = await fetch_pdf(req)
        return result
    except Exception as e:
        logger.error(f"fetch_pdf failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/tools/extract_text", response_model=ExtractTextResponse)
async def tool_extract_text(req: ExtractTextRequest) -> ExtractTextResponse:
    """Extract text from a PDF file."""
    try:
        result = await extract_text(req)
        return result
    except Exception as e:
        logger.error(f"extract_text failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/tools/analyze_paper", response_model=AnalyzePaperResponse)
async def tool_analyze_paper(req: AnalyzePaperRequest) -> AnalyzePaperResponse:
    """Analyze paper using Claude API."""
    try:
        result = await analyze_paper(req)
        return result
    except Exception as e:
        logger.error(f"analyze_paper failed: {e}")
        raise HTTPException(status_code=503, detail=str(e))


# ============================================================================
# Storage Management
# ============================================================================


@app.get("/tools/list_papers", response_model=StoredPapersResponse)
async def tool_list_papers() -> StoredPapersResponse:
    """List all stored papers."""
    try:
        papers = await list_stored_papers()
        return StoredPapersResponse(papers=papers)
    except Exception as e:
        logger.error(f"list_papers failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/tools/delete_paper/{filename}")
async def tool_delete_paper(filename: str) -> dict:
    """Delete a stored paper."""
    try:
        success = await delete_paper(filename)
        if success:
            return {"success": True, "message": f"Deleted {filename}"}
        else:
            raise HTTPException(status_code=404, detail="File not found")
    except ValueError as e:
        logger.warning(f"Invalid delete request: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"delete_paper failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Entry Point
# ============================================================================


if __name__ == "__main__":
    uvicorn.run(
        "server:app",
        host=settings.mcp_server_host,
        port=settings.mcp_server_port,
        reload=True,
        log_level="info",
    )
