# Hardware Telemetry & Test Metrics Dashboard

An engineering-centric, high-performance web dashboard designed to visualize hardware test data from manufacturing streams and post-packaging telemetry. The platform couples an intelligent, multi-agent supervisory router interface with highly interactive data analytics visualizations built using **Bokeh 3.9**.

The platform is engineered to function flawlessly in localized, air-gapped engineering environments, featuring a dual-layer recovery protocol that transparently pivots to rule-based Python parsing if external cloud orchestration limits are hit.

---

## 🏗️ Project Architecture & Directory Layout

The application enforces a strict separation of concerns, isolating offline data processing pipelines from the live Flask web threads.

```text
├── run.py                 # Core Flask Web Application Bootstrapper
└── src/
    ├── __init__.py
    ├── config.py          # Central System Path & Folder Provisions
    ├── utils.py           # Logging & System Telemetry Setup
    ├── agents/
    │   ├── router.py      # Multi-Agent Central Supervisor & Intent Router
    │   ├── wafer_agent.py
    │   └── packaged_agent.py
    ├── database/
    │   └── vector_store.py# Chroma DB Connection Initializer
    ├── ingestion/
    │   ├── processor.py   # Main CPU-bound Raw Matrix Processing Engine
    │   └── ingest_data.py # Data Seeding Orchestration Execution Script
    ├── routes/
    │   └── chat.py        # Chat & On-Demand Bokeh Payload Endpoints
    ├── static/
    │   └── js/
    │       └── chat.js    # Script Sandbox Interceptor & DOM Mount Mechanics
    └── templates/
        ├── base.html      # Hosts Global Bokeh 3.9 CDN Library Runtime Node Includes
        └── dashboard.html # Async Grid Split View Layout Containers
