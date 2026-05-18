# src/models/factory.py
import os
from flask import current_app
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_groq import ChatGroq
from langchain_core.callbacks import BaseCallbackHandler
from langchain_huggingface import HuggingFaceEmbeddings
from src.utils import setup_logger

logger = setup_logger("ModelFactory")

class FallbackLogger(BaseCallbackHandler):
    """
    Callback handler to capture LLM runtime errors.
    Triggers immediate warnings when rate limits (e.g., HTTP 429) or timeouts occur.
    """
    def on_llm_error(self, error, **kwargs):
        logger.warning(f"⚠️ Primary Model Failed: {error}. Attempting Fallback...")


def get_model(provider: str, tools: list):
    """
    Returns a tool-bound model based on the selected provider.
    Binds the requested infrastructure engineering tools directly to the model context.
    """
    config = {"callbacks": [FallbackLogger()]}

    if provider == "OpenAI":
        api_key = current_app.config.get("OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY")
        return ChatOpenAI(
            model="gpt-4o",
            api_key=api_key
        ).bind_tools(tools).with_config(config)

    elif provider == "Groq":
        api_key = current_app.config.get("GROQ_API_KEY") or os.getenv("GROQ_API_KEY")
        return ChatGroq(
            model="llama-3.3-70b-versatile",
            api_key=api_key
        ).bind_tools(tools).with_config(config)

    elif provider == "GoogleGemini":
        api_key = current_app.config.get("GOOGLE_API_KEY") or os.getenv("GOOGLE_API_KEY")
        return ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            api_key=api_key,
            convert_system_message_to_human=True,
            max_retries=0  # Immediate fallback on a 429 rate limit
        ).bind_tools(tools).with_config(config)

    elif provider == "Local":
        # Placeholder for an on-premise air-gapped LLM provider (e.g., local Ollama instance)
        # Ensure your local endpoint is accessible over localhost without external routing
        try:
            from langchain_community.llms import Ollama
            return Ollama(model="llama3").bind_tools(tools).with_config(config)
        except ImportError:
            raise ValueError(
                "Local LLM requested but dependencies are missing. "
                "Ensure langchain-community and Ollama are configured locally."
            )

    raise ValueError(f"Unsupported model provider: {provider}")


def get_embeddings(provider: str):
    """
    Returns the appropriate embedding model based on the provider.
    Ensures ingestion and search always utilize matching vector dimensions.
    """
    if provider == "OpenAI":
        return OpenAIEmbeddings(model="text-embedding-3-small")

    elif provider == "GoogleGemini":
        return GoogleGenerativeAIEmbeddings(model="models/embedding-001")

    elif provider == "Local":
        # Runs entirely on local CPU/GPU hardware. Free, private, and air-gapped!
        return HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

    raise ValueError(f"Provider {provider} not supported.")


# --- Application Context Helpers ---

def get_configured_llm(tools: list):
    """
    Helper function to automatically resolve and spin up the LLM
    defined in your application environment config.
    """
    # Automatically extracts provider choice directly from runtime configuration
    provider = current_app.config.get("LLM_PROVIDER", "Local")
    return get_model(provider=provider, tools=tools)


def get_configured_embeddings():
    """
    Helper function to automatically resolve and spin up the Embedding model
    defined in your application environment config.
    """
    # Automatically extracts embedding choice directly from runtime configuration
    provider = current_app.config.get("EMBEDDING_PROVIDER", "Local")
    return get_embeddings(provider=provider)
