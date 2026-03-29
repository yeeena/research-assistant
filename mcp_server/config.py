from pathlib import Path
from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict
import logging

logger = logging.getLogger(__name__)

try:
    class Settings(BaseSettings):
        """MCP-CFG-001: Configuration management with error handling"""

        # API Keys
        gemini_api_key: str
        gemini_model: str = "gemini-2.0-flash"

        # Server
        mcp_server_port: int = 8000
        mcp_server_host: str = "0.0.0.0"

        # Storage
        storage_base_path: Path = Path("./storage")

        # Timeouts (seconds)
        request_timeout: int = 30
        analyze_timeout: int = 120

        # File limits
        max_pdf_size_mb: int = 50

        # API configuration
        arxiv_base_url: str = "http://export.arxiv.org/api/query"
        crossref_base_url: str = "https://api.crossref.org/works"
        semantic_scholar_base_url: str = "https://api.semanticscholar.org/graph/v1/paper"

        # Crossref polite pool
        mailto: str = "research-assistant@example.com"

        model_config = SettingsConfigDict(
            env_file=str(Path(__file__).parent.parent / ".env"),
            case_sensitive=False,
            extra="ignore",  # MCP-CFG-004: Ignore extra fields from .env (like MCP_SERVER_URL which is for frontend)
        )

        @computed_field  # type: ignore
        @property
        def papers_dir(self) -> Path:
            """Compute papers directory path"""
            path = self.storage_base_path / "papers"
            try:
                path.mkdir(parents=True, exist_ok=True)
            except Exception as e:
                logger.error(f"MCP-CFG-002: Failed to create papers_dir {path}: {e}")
                raise
            return path

        @computed_field  # type: ignore
        @property
        def cache_dir(self) -> Path:
            """Compute cache directory path"""
            path = self.storage_base_path / "cache"
            try:
                path.mkdir(parents=True, exist_ok=True)
            except Exception as e:
                logger.error(f"MCP-CFG-003: Failed to create cache_dir {path}: {e}")
                raise
            return path

    settings = Settings()
    logger.info("MCP-CFG-000: Configuration loaded successfully")

except Exception as e:
    logger.critical(f"MCP-CFG-999: Failed to load configuration: {e}")
    raise
