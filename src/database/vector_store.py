# src/database/vector_store.py
from langchain_chroma import Chroma
from src.models.factory import get_configured_embeddings
from flask import current_app


def get_agent_vector_store(collection_name: str) -> Chroma:
    """
    Returns a localized Chroma vector store instance using the active Flask configuration context.
    """
    embeddings = get_configured_embeddings()

    # Pulled directly from the running factory application instance
    chroma_persist_dir = str(current_app.config['CHROMA_DIR'])

    vector_store = Chroma(
        collection_name=collection_name,
        embedding_function=embeddings,
        persist_directory=chroma_persist_dir
    )

    return vector_store
