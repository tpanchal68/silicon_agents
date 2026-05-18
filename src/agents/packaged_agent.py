# src/agents/packaged_agent.py
import os
import pandas as pd
from flask import current_app
from langchain.tools import tool
from src.database.vector_store import get_agent_vector_store
from src.models.factory import get_configured_llm
from src.utils import setup_logger

logger = setup_logger("PackagedAgent")

# Unique persistent collection name inside Chroma DB for this agent's domain
COLLECTION_NAME = "silicon_packaged_data"


def query_packaged_data(user_query: str) -> str:
    """
    Primary orchestration engine for the Packaged Silicon Agent.
    Resolves the semantic query against localized Chroma DB collections
    and passes relevant records to the tool-bound LLM context.
    """
    try:
        # 1. Connect to the isolated Chroma collection for packaged metrics
        vector_db = get_agent_vector_store(collection_name=COLLECTION_NAME)

        # 2. Extract the local dataset path from the configuration framework
        csv_path = current_app.config["DATA_DIR"] / "silicon_packaged_data_groups.csv"

        # 3. Dynamic Ingestion Check: If vector store is empty, seed it with the local CSV data
        collection_count = vector_db._collection.count()
        if collection_count == 0:
            logger.info(f"Chroma collection '{COLLECTION_NAME}' is empty. Seeding from {csv_path.name}...")
            seed_packaged_vector_store(vector_db, csv_path)

        # 4. Perform a local similarity vector search (k=5 records)
        logger.info(f"Performing local Chroma semantic search for query: '{user_query}'")
        relevant_docs = vector_db.similarity_search(user_query, k=5)

        # 5. Compile context chunks
        context_str = "\n\n".join([doc.page_content for doc in relevant_docs])
        if not context_str:
            context_str = "No specific semantic matching records found in local vector indices."

        # 6. Build the specialized domain prompt for the local agent engine
        system_instructions = (
            f"You are an expert Silicon Reliability and Post-Packaging Test Engineering Assistant.\n"
            f"Analyze the user's question using ONLY the provided confidential packaged unit context telemetry logs below.\n"
            f"The data covers downstream post-packaging performance metrics mapped to unique serial numbers (unit_id), "
            f"signal integrity parameters (eye_height_mv, eye_width_ps), thermal signatures (temp_die_center_c, temp_serdes_corner_c), "
            f"power consumption (total_power_w), built-in self-test states (bist_status_pass), and runtime uptime hours.\n\n"
            f"--- Confidential Context ---\n{context_str}\n\n"
            f"Provide a clear, technically precise summary. If the context doesn't contain the answer, "
            f"state exactly what data is missing based on the schema."
        )

        # 7. Execute the model based on your active .env setting (OpenAI, Groq, Gemini, or Local)
        packaged_llm = get_configured_llm(tools=[])
        response = packaged_llm.invoke([
            ("system", system_instructions),
            ("human", user_query)
        ])

        return response.content

    except Exception as e:
        logger.error(f"Error executing Packaged Agent pipeline: {str(e)}")
        return f"Packaged Agent Error: Unable to process request due to: {str(e)}"


def seed_packaged_vector_store(vector_db, csv_path: str):
    """
    Helper validation script. Automatically parses the source confidential CSV file,
    converts rows into rich textual metadata chunks, and indexes them in the local Chroma DB.
    """
    if not os.path.exists(csv_path):
        logger.error(f"Source file missing: {csv_path}. Please place the file in your src/data/ directory.")
        return

    df = pd.read_csv(csv_path)
    text_chunks = []
    metadatas = []

    # Iterate through rows to construct descriptive text chunks for your vector engine
    for idx, row in df.iterrows():
        chunk_text = (
            f"Timestamp: {row.get('Timestamp')} | Unit ID: {row.get('unit_id')} | "
            f"Wafer Origin ID: {row.get('wafer_id')} | Die Coordinates: ({row.get('die_x')}, {row.get('die_y')}) | "
            f"Core Voltage: {row.get('v_core_v')}V | Memory Voltage: {row.get('v_mem_v')}V | "
            f"IDDQ Current: {row.get('i_ddq_ma')} mA | Total Power: {row.get('total_power_w')} W | "
            f"Fan Speed: {row.get('fan_speed_rpm')} RPM | Mean Squared Error: {row.get('mse_db')} dB | "
            f"Signal Integrity - Eye Height: {row.get('eye_height_mv')} mV, Eye Width: {row.get('eye_width_ps')} ps | "
            f"Thermal Signature - Die Center: {row.get('temp_die_center_c')} C, SerDes Corner: {row.get('temp_serdes_corner_c')} C | "
            f"Ring Oscillator Speed: {row.get('ring_osc_speed_ghz')} GHz | Critical Path Delay: {row.get('crit_path_delay_ps')} ps | "
            f"Leakage Current: {row.get('leakage_current_ua')} uA | BIST Status: {'PASS' if row.get('bist_status_pass') == 1 else 'FAIL'} | "
            f"Interrupt Latency: {row.get('interrupt_lat_us')} us | PCIe Retry Count: {row.get('pcie_retry_count')} | "
            f"Correctable ECC Errors: {row.get('correctable_ecc_errors')} | System Uptime: {row.get('uptime_hrs')} hrs"
        )
        text_chunks.append(chunk_text)
        metadatas.append({
            "unit_id": str(row.get('unit_id')),
            "wafer_id": int(row.get('wafer_id')),
            "bist_status": "PASS" if row.get('bist_status_pass') == 1 else "FAIL"
        })

    # Batch ingest documents into your persistent local Chroma DB directory
    vector_db.add_texts(texts=text_chunks, metadatas=metadatas)
    logger.info(f"Successfully indexed {len(text_chunks)} packaged telemetry records into local vector storage.")
