# src/routes/chat.py
from flask import Blueprint, render_template, request, jsonify
import pandas as pd
from src.agents.router import handle_single_chat_input
from src.database.vector_store import get_agent_vector_store
from src.utils import setup_logger

from bokeh.plotting import figure
from bokeh.embed import components
from bokeh.models import HoverTool, ColumnDataSource

logger = setup_logger("ChatBlueprint")
chat_bp = Blueprint('chat', __name__)


@chat_bp.route('/')
def homepage():
    """Serves the dashboard instantly. No database connections executed on load."""
    return render_template('dashboard.html')


def _parse_vector_documents(documents) -> pd.DataFrame:
    """
    Helper utility to reconstruct a structural Pandas DataFrame directly
    from the pipe-separated strings pulled out of the Chroma vector collection.
    """
    parsed_rows = []
    for doc_text in documents:
        if not doc_text:
            continue
        row_dict = {}
        parts = doc_text.split(" | ")
        for part in parts:
            if ":" in part:
                col, val = part.split(":", 1)
                col = col.strip().lower()  # Normalize keys to lowercase for foolproof access
                val = val.strip()

                try:
                    if "." in val:
                        row_dict[col] = float(val)
                    else:
                        row_dict[col] = int(val)
                except ValueError:
                    row_dict[col] = val
        if row_dict:
            parsed_rows.append(row_dict)

    return pd.DataFrame(parsed_rows)


def _generate_ondemand_wafer_plot():
    """Extracts embedded wafer records on-demand from the vector database."""
    try:
        wafer_db = get_agent_vector_store(collection_name="wafer_test_records")
        wafer_data = wafer_db._collection.get(include=["documents"], limit=600)

        if not wafer_data or not wafer_data.get('documents'):
            logger.warning("No documents found in 'wafer_test_records' collection.")
            return None, None

        df = _parse_vector_documents(wafer_data['documents'])
        if df.empty: return None, None

        x_col = 'die_x' if 'die_x' in df.columns else df.columns[0]
        y_col = 'die_y' if 'die_y' in df.columns else df.columns[1]
        status_col = 'test_status' if 'test_status' in df.columns else None

        source_data = {
            'x': df[x_col].tolist() if x_col in df.columns else [],
            'y': df[y_col].tolist() if y_col in df.columns else [],
            'status': df[status_col].tolist() if status_col and status_col in df.columns else ['FAIL'] * len(df),
            'sram': df['sram_fails'].tolist() if 'sram_fails' in df.columns else [0] * len(df),
            'equip': df['equip_id'].tolist() if 'equip_id' in df.columns else ['Unknown'] * len(df),
            'lot': df['lot_id'].tolist() if 'lot_id' in df.columns else ['Unknown'] * len(df)
        }

        from bokeh.transform import factor_cmap
        source = ColumnDataSource(data=source_data)
        p = figure(title="On-Demand Wafer Map Sort (Vector DB)", height=280, sizing_mode="stretch_width",
                   background_fill_color="#1f2937", border_fill_color="#111827", tools="pan,wheel_zoom,box_zoom,reset")
        p.title.text_color = "#f3f4f6"

        p.scatter('x', 'y', size=9, source=source, marker="circle", alpha=0.8,
                  fill_color=factor_cmap('status', palette=['#10b981', '#ef4444'], factors=['PASS', 'FAIL']),
                  line_color="#374151", legend_group='status')
        p.add_tools(HoverTool(tooltips=[("Coordinates", "(@x, @y)"), ("Status", "@status"), ("SRAM Fails", "@sram")]))
        return components(p)
    except Exception as e:
        logger.error(f"Failed wafer map: {str(e)}")
        return None, None


def _generate_ondemand_packaged_plot():
    """
    NEW: Extracts embedded post-packaging telemetry from the vector database
    and constructs a Critical Path Delay vs Total Power Consumption chart.
    """
    try:
        packaged_db = get_agent_vector_store(collection_name="silicon_packaged_data")
        packaged_data = packaged_db._collection.get(include=["documents"], limit=600)

        if not packaged_data or not packaged_data.get('documents'):
            logger.warning("No documents found in 'silicon_packaged_data' collection to plot.")
            return None, None

        df = _parse_vector_documents(packaged_data['documents'])
        if df.empty:
            logger.warning("Parsed telemetry documents resulted in an empty DataFrame.")
            return None, None

        # Resolve keys accurately from lowercase normalized columns
        power_col = 'total_power_w' if 'total_power_w' in df.columns else ('power' if 'power' in df.columns else None)
        delay_col = 'crit_path_delay_ps' if 'crit_path_delay_ps' in df.columns else (
            'delay' if 'delay' in df.columns else None)

        # Dynamic fallback locator if specific column tokens match uniquely
        if not power_col or not delay_col:
            for col in df.columns:
                if 'power' in col or 'watt' in col: power_col = col
                if 'delay' in col or 'path' in col or 'ps' in col: delay_col = col

        logger.info(f"Mapping Packaged Telemetry columns -> X (Power): '{power_col}', Y (Delay): '{delay_col}'")

        source_data = {
            'power': df[power_col].tolist() if power_col in df.columns else [],
            'delay': df[delay_col].tolist() if delay_col in df.columns else [],
            'unit_id': df['unit_id'].tolist() if 'unit_id' in df.columns else ['Unknown'] * len(df),
            'bist': df['bist_status_pass'].tolist() if 'bist_status_pass' in df.columns else ['Unknown'] * len(df)
        }

        source = ColumnDataSource(data=source_data)

        p = figure(
            title="On-Demand Telemetry: Critical Path Delay vs Total Power",
            height=280, sizing_mode="stretch_width",
            background_fill_color="#1f2937", border_fill_color="#111827",
            tools="pan,wheel_zoom,box_zoom,reset"
        )
        p.title.text_color = "#f3f4f6"
        p.xaxis.axis_label = "Total Power Consumption (W)"
        p.yaxis.axis_label = "Critical Path Delay (ps)"
        p.xaxis.axis_label_text_color = "#9ca3af"
        p.yaxis.axis_label_text_color = "#9ca3af"

        # Plot telemetry distribution points using triangular markers
        p.scatter(
            'power', 'delay', size=8, source=source, marker="triangle",
            alpha=0.6, color="#60a5fa", line_color="#2563eb"
        )

        p.add_tools(HoverTool(tooltips=[
            ("Unit Serial", "@unit_id"),
            ("Power Drawing", "@power{0.00} W"),
            ("Path Delay", "@delay ps"),
            ("BIST Status", "@bist")
        ]))

        return components(p)

    except Exception as e:
        logger.error(f"Failed to compile dynamic on-demand telemetry plot: {str(e)}")
        return None, None


@chat_bp.route('/chat', methods=['POST'])
def chat_endpoint():
    try:
        data = request.get_json() or {}
        user_prompt = data.get("message", "").strip()

        if not user_prompt:
            return jsonify({"status": "error", "message": "Message cannot be empty."}), 400

        agent_response = handle_single_chat_input(user_prompt)

        visual_payload = {"has_plot": False}
        prompt_lower = user_prompt.lower()

        # Intercept Rule A: Wafer Plot Request
        if "wafer map" in prompt_lower or "plot wafer" in prompt_lower:
            plot_res = _generate_ondemand_wafer_plot()
            if plot_res and plot_res[0] and plot_res[1]:
                visual_payload = {
                    "has_plot": True,
                    "target_container": "wafer",
                    "div_html": plot_res[1],
                    "script_js": plot_res[0]
                }

        # Intercept Rule B: Telemetry/Packaging Distribution Request
        elif "telemetry" in prompt_lower or "distribution" in prompt_lower or "packaged" in prompt_lower:
            plot_res = _generate_ondemand_packaged_plot()
            if plot_res and plot_res[0] and plot_res[1]:
                visual_payload = {
                    "has_plot": True,
                    "target_container": "packaged",
                    "div_html": plot_res[1],
                    "script_js": plot_res[0]
                }

        return jsonify({
            "status": "success",
            "response": agent_response,
            "visuals": visual_payload
        }), 200

    except Exception as e:
        logger.error(f"Error at chat API: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500
