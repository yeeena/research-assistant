import logging
import asyncio
import google.generativeai as genai

from config import settings
from models import AnalyzePaperRequest, AnalyzePaperResponse

logger = logging.getLogger(__name__)


async def analyze_paper(req: AnalyzePaperRequest) -> AnalyzePaperResponse:
    """
    MCP-ANALYZE-001: Analyze paper text using Gemini API.
    Responds in Korean by default.
    """

    prompt = f"""You are a research assistant helping scholars analyze academic papers.
Always respond in Korean unless the user explicitly asks for another language.
Be thorough but concise. Use markdown formatting in your response.
Focus on key insights, methodology, and limitations.

다음 논문 텍스트를 분석해주세요.

질문: {req.question}

논문 내용:
{req.text}"""

    try:
        genai.configure(api_key=settings.gemini_api_key)
        model = genai.GenerativeModel(settings.gemini_model)

        # Run synchronous Gemini call in thread to avoid blocking event loop
        response = await asyncio.to_thread(
            model.generate_content,
            prompt,
            generation_config=genai.GenerationConfig(max_output_tokens=4096),
        )

        answer = response.text if response.text else ""

        return AnalyzePaperResponse(answer=answer)

    except Exception as e:
        logger.error(f"Failed to analyze paper: {e}")
        raise RuntimeError(f"Analysis failed: {str(e)[:200]}")
