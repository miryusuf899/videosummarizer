import logging
import time
from .base import AIResponse, BaseAIProvider
from .groq_provider import GroqProvider
from .gemini_provider import GeminiProvider
from .openrouter_provider import OpenRouterProvider
from .huggingface_provider import HuggingFaceProvider

logger = logging.getLogger(__name__)


class AIRouter:
    def __init__(self):
        self.providers = [
            GroqProvider(),
            GeminiProvider(),
            OpenRouterProvider(),
            HuggingFaceProvider(),
        ]

    def get_available_providers(self):
        return [p for p in self.providers if p.is_available()]

    async def complete(self, prompt: str, system: str = "") -> AIResponse:
        available = self.get_available_providers()
        if not available:
            return AIResponse(
                content="No AI providers configured. Please add API keys to .env",
                provider="none",
                model="none",
                success=False,
                error="No providers configured",
            )

        last_error = ""
        for provider in available:
            try:
                logger.info(f"Trying provider: {provider.name}")
                start = time.time()
                response = await provider.complete(prompt, system)
                elapsed = int((time.time() - start) * 1000)
                logger.info(f"Provider {provider.name} OK in {elapsed}ms")
                return response
            except Exception as e:
                last_error = str(e)
                logger.warning(f"Provider {provider.name} failed: {e}")
                continue

        return AIResponse(
            content="All AI providers failed.",
            provider="none",
            model="none",
            success=False,
            error=last_error,
        )


ai_router = AIRouter()
