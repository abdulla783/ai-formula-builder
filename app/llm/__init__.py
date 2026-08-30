import os

from app.llm.base import LLMProvider
from app.llm.mock_provider import MockLLMProvider


def get_llm_provider() -> LLMProvider:
    provider = os.getenv("LLM_PROVIDER", "mock").lower()
    if provider == "openrouter":
        from app.llm.openrouter_provider import OpenRouterProvider

        return OpenRouterProvider()
    if provider == "nvidia":
        from app.llm.nvidia_provider import NvidiaProvider

        return NvidiaProvider()
    return MockLLMProvider()
