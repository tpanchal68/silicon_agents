# src/ingestion/processor.py
import os
import sys
import uuid
import warnings
import logging
import pandas as pd

# EMERGENCY INTEL MAC OVERRIDE:
# If PyTorch isn't loaded globally, patch 'sys.modules' so 'transformers'
# can read type-hints like 'nn.Module' without crashing!
try:
    import torch
    import torch.nn as nn
except ImportError:
    # Fake a structural namespace so type-hints don't break line 62 of accelerate.py
    class MockNNModule:
        Module = object
    sys.modules['torch'] = sys.modules.get('torch', object)
    sys.modules['torch.nn'] = MockNNModule
    import torch.nn as nn

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document
from src.config import Config
from src.utils import setup_logger


os.environ["TOKENIZERS_PARALLELISM"] = "false"
warnings.filterwarnings("ignore", category=UserWarning)
logging.getLogger("transformers.modeling_utils").setLevel(logging.ERROR)

logger = setup_logger("SiliconDataProcessor")


class SiliconDataProcessor:
    def __init__(self, collection_name: str):
        # Bypasses PyTorch auto-detection layer to run cleanly on your Intel Mac
        self.embeddings = HuggingFaceEmbeddings(
            model_name="all-MiniLM-L6-v2",
            model_kwargs={'device': 'cpu'}
        )
        self.persist_directory = str(Config.CHROMA_DIR)
        self.collection_name = collection_name
        self._init_db()

    def _init_db(self):
        self.vector_db = Chroma(
            collection_name=self.collection_name,
            embedding_function=self.embeddings,
            persist_directory=self.persist_directory
        )

    def process_dataframe(self, df: pd.DataFrame, topic: str):
        documents = []
        for _, row in df.iterrows():
            content_parts = [f"{col}: {row[col]}" for col in df.columns]
            metadata = {"topic": topic}

            for col in df.columns:
                if pd.api.types.is_numeric_dtype(df[col]):
                    val = row[col]
                    metadata[col] = float(val) if pd.notna(val) else 0.0

            documents.append(
                Document(
                    page_content=" | ".join(content_parts),
                    metadata=metadata,
                    id=str(uuid.uuid4())
                )
            )

        if documents:
            self.vector_db.add_documents(documents)
            logger.info(
                f"✅ [{topic}] Ingested {len(documents)} telemetry rows into collection '{self.collection_name}'.")
