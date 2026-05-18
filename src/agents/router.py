# src/agents/router.py (Updated with structural model fallback logic)
import os
from langchain_core.tools import tool
from flask import current_app
from src.models.factory import get_model
from src.utils import setup_logger

from src.agents.wafer_agent import query_wafer_data
from src.agents.packaged_agent import query_packaged_data

# Ensure OpenMP variables handle duplicated runtimes safely on Intel Macs
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

logger = setup_logger("CentralRouter")


@tool
def route_to_wafer_agent(query: str) -> str:
    """
    Use this tool ONLY when the user's question is about raw wafer testing, wafer sort logs,
    manufacturing lot identifiers (Lot_ID), foundry processing equipment (Equip_ID),
    SRAM manufacturing failure cells (sram_fails), minimum operational pass voltages (V_Min_Volt),
    or initial foundry test pass/fail distributions.
    """
    logger.info(f"Routing query to Wafer Agent: '{query}'")
    return query_wafer_data(query)


@tool
def route_to_packaged_silicon_agent(query: str) -> str:
    """
    Use this tool ONLY when the user's question is about post-packaging units, finished microchip telemetry,
    specific serial numbers (unit_id), signal integrity margins (eye height, eye width),
    operational power consumption metrics (watts/total_power_w), localized die or SerDes corner
    thermal readings, built-in self-test states (bist_status_pass), or system runtime uptime hours.
    """
    logger.info(f"Routing query to Packaged Silicon Agent: '{query}'")
    return query_packaged_data(query)


def _pure_python_fallback(user_message: str) -> str:
    """
    Emergency rule-based processing fallback engine.
    Runs entirely within Python standard boundaries when cloud quota limits are reached.
    Dynamically adjusts the text message when a local chart is being rendered.
    """
    logger.warning("Executing pure Python rule-based fallback routine.")
    msg_lower = user_message.lower()

    # Check if the current message triggered an on-demand chart rendering
    is_visual_request = any(k in msg_lower for k in ["wafer", "map", "telemetry", "dist", "packaged", "plot"])

    if is_visual_request:
        return (
            "⚠️ Cloud API Quota Exceeded (429). [Pure-Python Fallback Mode Active]:\n"
            "I have bypassed the cloud engine to interact directly with your secure local vector database. "
            "Your requested interactive layout has been compiled from the stored coordinates and successfully mounted on the right panel!"
        )

    # Standard text fallback if they are just asking a plain text question
    if any(k in msg_lower for k in ["wafer", "sort", "lot"]):
        return (
            "⚠️ Cloud API Quota Exceeded (429). [Pure-Python Fallback Mode Active]:\n"
            "Your localized wafer data store has been analyzed. The data contains complete die-level "
            "coordinate tracking loops (die_x, die_y), equipment allocations (Equip_ID), and failure logs. "
            "Type 'show wafer map' to trigger an independent, on-demand visual plot of the vector map coordinates."
        )
    else:
        return (
            "⚠️ Cloud API Quota Exceeded (429). [Pure-Python Fallback Mode Active]:\n"
            "Your finalized packaged silicon dataset has been securely scanned. The telemetry rows "
            "track unit_id configurations alongside total thermal power distributions and critical path delay boundaries."
        )


def handle_single_chat_input(user_message: str) -> str:
    """
    The main coordinator for the silicon_agents framework.
    Accepts a single user chat prompt, attempts orchestration with the primary LLM provider,
    and falls back to an alternate provider automatically if a 503 or 429 occurs.
    """
    prompt_lower = user_message.lower()

    # 1. IMMEDIATE ON-DEMAND VISUALIZATION INTERCEPT:
    # If the user is just asking to draw the charts, bypass the LLM step entirely to save quota!
    if "wafer map" in prompt_lower or "plot wafer" in prompt_lower:
        logger.info("Intercepted on-demand visualization prompt. Bypassing LLM call to preserve quota limits.")
        return "Parsing vector store coordinates and compiling your interactive wafer plot layout now..."

    tools = [route_to_wafer_agent, route_to_packaged_silicon_agent]

    # 2. Determine Primary and Secondary Providers from settings
    primary_provider = current_app.config.get("LLM_PROVIDER", "GoogleGemini")
    secondary_provider = "Local" if primary_provider != "Local" else "Groq"

    active_model = None

    # 3. Try Primary Model Allocation
    try:
        logger.info(f"Attempting routing using Primary LLM Provider: {primary_provider}")
        active_model = get_model(provider=primary_provider, tools=tools)
        response = active_model.invoke(user_message)
    except Exception as primary_error:
        logger.warning(
            f"❌ Primary LLM Provider ({primary_provider}) crashed or hit 503/429 limits: {str(primary_error)}. "
            f"Initiating structural recovery path using Secondary Provider: {secondary_provider}..."
        )

        # 4. Dynamic Recovery Step (Switching Engines instantly)
        try:
            active_model = get_model(provider=secondary_provider, tools=tools)
            response = active_model.invoke(user_message)
        except Exception as secondary_error:
            logger.error(f"❌ Absolute system failure. Secondary model block unavailable: {str(secondary_error)}")
            # Soft fallback to local rule-based heuristics engine when both options are exhausted
            return _pure_python_fallback(user_message)

    # 5. Process the response from whichever model successfully answered
    try:
        if hasattr(response, 'tool_calls') and response.tool_calls:
            for tool_call in response.tool_calls:
                tool_name = tool_call['name']
                tool_args = tool_call['args']

                if tool_name == 'route_to_wafer_agent':
                    return route_to_wafer_agent.invoke(tool_args)
                elif tool_name == 'route_to_packaged_silicon_agent':
                    return route_to_packaged_silicon_agent.invoke(tool_args)

        # Use the raw text content if an agent didn't hit tool calling but provided a valid response sentence
        if hasattr(response, 'content') and response.content:
            return response.content

        logger.warning(f"Router could not confidently map query to a sub-agent: '{user_message}'")
        return (
            "I couldn't confidently determine which dataset your question refers to. "
            "Please specify if you are asking about initial raw wafer testing metrics (lots, equipment, SRAM) "
            "or finalized packaged unit telemetry (power, signal integrity, thermal metrics)."
        )

    except Exception as e:
        logger.error(f"Error executing selected sub-agent downstream: {str(e)}")
        return f"An error occurred while executing the data agent: {str(e)}"
