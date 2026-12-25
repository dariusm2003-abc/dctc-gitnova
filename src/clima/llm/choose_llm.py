from clima.llm.base import PROVIDER
from clima.llm.providers.google_ai.google_ai_prov import GoogleAIProvider
from clima.llm.providers.openai.openai_prov import OpenAIProvider


def choose_llm(
    provider:PROVIDER
) -> OpenAIProvider | GoogleAIProvider:

    if provider == "openai":
        return OpenAIProvider()

    elif provider == "google_ai":
        return GoogleAIProvider()

    raise ValueError(
        f"Unsupported provider {provider!r}; choose 'openai' or 'google_ai'"
    )