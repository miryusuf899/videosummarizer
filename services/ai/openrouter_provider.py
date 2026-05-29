import httpx
from django.conf import settings
from .base import BaseAIProvider, AIResponse


class OpenRouterProvider(BaseAIProvider):
    name = "openrouter"
    base_url = "https://openrouter.ai/api/v1/chat/completions"

    def __init__(self):
        self.api_key = settings.AI_PROVIDERS.get("openrouter", {}).get("api_key", "")
        self.model = settings.AI_PROVIDERS.get("openrouter", {}).get("model", "mistralai/mistral-7b-instruct")

    def is_available(self):
        return bool(self.api_key)

    async def complete(self, prompt: str, system: str = "") -> AIResponse:
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                self.base_url,
                headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                json={"model": self.model, "messages": messages, "max_tokens": 2000},
            )
            response.raise_for_status()
            data = response.json()
            return AIResponse(
                content=data["choices"][0]["message"]["content"],
                provider=self.name,
                model=self.model,
            )
