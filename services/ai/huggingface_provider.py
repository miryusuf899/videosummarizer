import httpx
from django.conf import settings
from .base import BaseAIProvider, AIResponse


class HuggingFaceProvider(BaseAIProvider):
    name = "huggingface"
    base_url = "https://api-inference.huggingface.co/models"

    def __init__(self):
        self.api_key = settings.AI_PROVIDERS.get("huggingface", {}).get("api_key", "")
        self.model = settings.AI_PROVIDERS.get("huggingface", {}).get("model", "facebook/bart-large-cnn")

    def is_available(self):
        return bool(self.api_key)

    async def complete(self, prompt: str, system: str = "") -> AIResponse:
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                f"{self.base_url}/{self.model}",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={"inputs": prompt[:1000], "parameters": {"max_length": 500}},
            )
            response.raise_for_status()
            data = response.json()
            if isinstance(data, list):
                content = data[0].get("summary_text") or data[0].get("generated_text", "")
            else:
                content = str(data)
            return AIResponse(content=content, provider=self.name, model=self.model)
