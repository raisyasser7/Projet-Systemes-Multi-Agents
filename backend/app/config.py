"""Configuration centrale : modèle LLM, constantes éthiques.

Le projet utilise un modèle Claude (Anthropic) via LangChain. Le modèle est
configurable par variable d'environnement afin de pouvoir basculer facilement
entre Opus / Sonnet / Haiku selon le budget.
"""

import os
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()

# Fournisseur LLM : "anthropic" (Claude) ou "groq" (Llama, etc.).
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "anthropic").lower()

# Modèle par défaut selon le fournisseur (configurable via MODEL_NAME).
_DEFAULT_MODELS = {
    "anthropic": "claude-opus-4-8",   # aussi : claude-sonnet-4-6, claude-haiku-4-5
    "groq": "llama-3.3-70b-versatile",  # aussi : llama-3.1-8b-instant
}
MODEL_NAME = os.getenv("MODEL_NAME") or _DEFAULT_MODELS.get(LLM_PROVIDER, "claude-opus-4-8")
MAX_TOKENS = int(os.getenv("MAX_TOKENS", "2000"))

# Mention éthique obligatoire (section 2 du cahier des charges).
DISCLAIMER = "Ce système ne remplace pas une consultation médicale."

NB_QUESTIONS = 5


@lru_cache(maxsize=1)
def get_llm():
    """Retourne une instance partagée du modèle de chat selon LLM_PROVIDER.

    On ne fixe pas `temperature` : certains modèles Claude (Opus 4.7/4.8) le
    rejettent, et les intégrations LangChain ne l'envoient pas s'il est absent.
    """
    if LLM_PROVIDER == "groq":
        from langchain_groq import ChatGroq

        return ChatGroq(model=MODEL_NAME, max_tokens=MAX_TOKENS, timeout=120)

    from langchain_anthropic import ChatAnthropic

    return ChatAnthropic(model=MODEL_NAME, max_tokens=MAX_TOKENS, timeout=120)
