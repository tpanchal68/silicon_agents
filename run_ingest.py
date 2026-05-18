# run_ingest.py
import os
import sys

# CRITICAL: Fixes the duplicate OpenMP engine collision on Intel Macs
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
os.environ["TOKENIZERS_PARALLELISM"] = "false"

from dotenv import load_dotenv
load_dotenv()

from src.ingestion.ingest_silicon_data import run_silicon_ingestion

if __name__ == "__main__":
    run_silicon_ingestion()
