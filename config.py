"""Configuration for the Aegis Knowledge Ingestion & Query System."""

from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent
WORKSPACE_ROOT = PROJECT_ROOT.parent

DEFAULT_RAW_DATASET_DIR = WORKSPACE_ROOT / "aegis-dataset" / "aegis-dataset"
RAW_DATASET_DIR = Path(os.getenv("AEGIS_DATASET_DIR", str(DEFAULT_RAW_DATASET_DIR))).resolve()

DATA_DIR = Path(os.getenv("AEGIS_DATA_DIR", str(PROJECT_ROOT / "data"))).resolve()
PROCESSED_DIR = DATA_DIR / "processed"
KNOWLEDGE_DIR = DATA_DIR / "knowledge"
DB_PATH = Path(os.getenv("AEGIS_DB_PATH", str(KNOWLEDGE_DIR / "aegis_knowledge.db"))).resolve()
FAISS_INDEX_PATH = Path(os.getenv("AEGIS_FAISS_PATH", str(KNOWLEDGE_DIR / "aegis_faiss.index"))).resolve()
FAISS_META_PATH = Path(os.getenv("AEGIS_FAISS_META_PATH", str(KNOWLEDGE_DIR / "aegis_faiss_meta.json"))).resolve()

EMBEDDING_MODEL_NAME = os.getenv("AEGIS_EMBEDDING_MODEL", "all-MiniLM-L6-v2")

# Optional LLM configuration (deterministic retrieval-only mode if unset)
LLM_PROVIDER = os.getenv("AEGIS_LLM_PROVIDER", "none").lower()  # none | openai | gemini | anthropic
LLM_MODEL = os.getenv("AEGIS_LLM_MODEL", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
LLM_BASE_URL = os.getenv("AEGIS_LLM_BASE_URL", "")

API_HOST = os.getenv("AEGIS_API_HOST", "127.0.0.1")
API_PORT = int(os.getenv("AEGIS_API_PORT", "8000"))

# Trust hierarchy (higher = more authoritative)
TRUST_HIERARCHY: dict[str, int] = {
    "ecn": 100,
    "official_spec": 95,
    "official_reference": 90,
    "official_diagram": 85,
    "config_export": 80,
    "hmi_observation": 70,
    "field_record": 65,
    "training_material": 55,
    "superseded_spec": 40,
    "low_trust_observation": 20,
    "irrelevant_noise": 5,
}
