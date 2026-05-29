import httpx
from django.conf import settings
from .base import BaseAIProvider, AIResponse


class GeminiProvider(BaseAIProvider):
    name = "gemini"
    base_url = "https://generativelanguage.googleapis.com/v1beta/models"

    def __init__(self):
        self.api_key = settings.AI_PROVIDERS.get("gemini", {}).get("api_key", "")
        self.model = settings.AI_PROVIDERS.get("gemini", {}).get("model", "gemini-1.5-flash")

    def is_available(self):
        return bool(self.api_key)

    async def complete(self, prompt: str, system: str = "") -> AIResponse:
        full_prompt = (system + "\n\n" + prompt) if system else prompt
        url = f"{self.base_url}/{self.model}:generateContent?key={self.api_key}"
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                url,
                json={"contents": [{"parts": [{"text": full_prompt}]}]},
            )
            response.raise_for_status()
            data = response.json()
            content = data["candidates"][0]["content"]["parts"][0]["text"]
            return AIResponse(content=content, provider=self.name, model=self.model)
