# src/ingestion/ingest_silicon_data.py
import os
import pandas as pd
from src.config import Config
from src.ingestion.processor import SiliconDataProcessor


def run_silicon_ingestion():
    print("🚀 Starting Internal Ingestion Pipeline for Silicon Agents...")

    # Targeted datasets sitting in src/data/
    datasets = {
        "wafer_test_records": {
            "file": Config.RAW_DATA_DIR / "wafer_test_records_20260402.csv",
            "collection": "wafer_test_records"
        },
        "silicon_packaged_data": {
            "file": Config.RAW_DATA_DIR / "silicon_packaged_data_groups.csv",
            "collection": "silicon_packaged_data"
        }
    }

    for topic, meta in datasets.items():
        csv_path = meta["file"]
        collection_name = meta["collection"]

        if not os.path.exists(csv_path):
            print(f"⚠️ Skipping {topic}: Source dataset missing at {csv_path}")
            continue

        print(f"Parsing data for storage field: {topic}...")
        df = pd.read_csv(csv_path)

        processor = SiliconDataProcessor(collection_name=collection_name)
        processor.process_dataframe(df=df, topic=topic)
        print(f"✅ Finished indexing vector collection for: {topic}\n")

    print("🎉 Ingestion Complete! Vector database is fully seeded on disk.")
