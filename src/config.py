# src/config.py
import os
from datetime import timedelta
from tzlocal import get_localzone
from pathlib import Path


class Config:
    """Base configuration settings for the silicon_agents framework."""
    SECRET_KEY = os.environ.get('SECRET_KEY', 'default_secret_key_for_dev')

    # 1. Path Orchestration
    # BASEDIR resolves to the project root (the folder containing the 'src' directory)
    BASEDIR = Path(__file__).resolve().parent.parent

    # 2. Directory Structure (Enforcing modular src layout) [cite: 2025-12-04]
    SRC_DIR = BASEDIR / "src"
    DATA_DIR = SRC_DIR / "data"
    RAW_DATA_DIR = DATA_DIR / "raw_data"

    # NEW: Secure containment folder dedicated to persistent local vector indexing
    CHROMA_DIR = DATA_DIR / "chroma_db"

    # 3. Automated Provisioning
    # Ensures the platform's governed ecosystem is ready for data ingestion on boot
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)  # Ensures raw_data directory safety
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)

    CACHE_DB_PATH = DATA_DIR / "cache_data.db"
    PIPELINE_DB_PATH = DATA_DIR / "app_data.db"
    SQLALCHEMY_DATABASE_URI = f"sqlite:///{PIPELINE_DB_PATH}"
    CACHE_DATABASE_URI = f"sqlite:///{CACHE_DB_PATH}"

    # Database 2 (Bind): Cache Data (cache.db) - defined using custom SQLAlchemy binds
    SQLALCHEMY_BINDS = {
        'cache': CACHE_DATABASE_URI
    }

    # Suppress deprecation warning
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # --- Agentic AI / LLM Configurations ---
    LLM_PROVIDER = os.environ.get('LLM_PROVIDER', 'Local')
    EMBEDDING_PROVIDER = os.environ.get('EMBEDDING_PROVIDER', 'Local')

    # System APIs (Safely mapped from your environment configuration)
    OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY', '')
    GROQ_API_KEY = os.environ.get('GROQ_API_KEY', '')
    GOOGLE_API_KEY = os.environ.get('GOOGLE_API_KEY', os.environ.get('GEMINI_API_KEY', ''))

    # --- APScheduler Configuration ---
    SCHEDULER_API_ENABLED = True  # Allows you to see job status via /scheduler/jobs
    SCHEDULER_TIMEZONE = str(get_localzone())


class DevelopmentConfig(Config):
    """Development environment configuration."""
    DEBUG = True
    SESSION_COOKIE_SECURE = False
    PERMANENT_SESSION_LIFETIME = timedelta(hours=1)


class ProductionConfig(Config):
    """Production environment configuration."""
    DEBUG = False
    SESSION_COOKIE_SECURE = True  # Require HTTPS for cookies
    