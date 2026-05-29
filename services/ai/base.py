from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class AIResponse:
    content: str
    provider: str
    model: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    success: bool = True
    error: str = ""


class BaseAIProvider(ABC):
    name: str = ""
    model: str = ""

    @abstractmethod
    async def complete(self, prompt: str, system: str = "") -> AIResponse:
        pass

    @abstractmethod
    def is_available(self) -> bool:
        pass
