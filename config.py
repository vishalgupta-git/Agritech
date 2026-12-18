"""
Shared configuration for the Agritech RAG system.
All values can be overridden via environment variables (or a .env file);
the defaults below match a standard local setup.
"""

import os

from dotenv import load_dotenv

load_dotenv()

# Vector store
CHROMA_DB_PATH = os.getenv("CHROMA_DB_PATH", "./chroma_db")
COLLECTION_NAME = os.getenv("CHROMA_COLLECTION_NAME", "sugarcane_guidelines")

# Embeddings (changing the model requires re-running data_ingestion.py)
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "intfloat/multilingual-e5-small")

# Ollama LLM
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3:8b")
# Context window: must hold RETRIEVER_K full pages plus the answer
LLM_NUM_CTX = int(os.getenv("LLM_NUM_CTX", "8192"))
# Limits per answer: length in tokens, and total generation time in seconds
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "400"))
LLM_TIMEOUT = float(os.getenv("LLM_TIMEOUT", "60"))

# Retrieval: fetch RERANK_FETCH_K chunks, re-rank them, keep the best chunk from
# each of the top RETRIEVER_K pages.
# Set RERANKER_MODEL to an empty string to disable re-ranking.
RETRIEVER_K = int(os.getenv("RETRIEVER_K", "4"))
RERANKER_MODEL = os.getenv("RERANKER_MODEL", "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1")
RERANK_FETCH_K = int(os.getenv("RERANK_FETCH_K", "40"))

# Ingestion
DATA_DIR = os.getenv("DATA_DIR", "./agri_data")
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "1000"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "200"))

# API server
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8001"))
MAX_PROMPT_LENGTH = int(os.getenv("MAX_PROMPT_LENGTH", "2000"))

# Optional CORS origins, comma-separated (e.g. "https://myapp.example.com").
# Leave empty to disable CORS (no browser origins allowed).
ALLOWED_ORIGINS = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "").split(",") if o.strip()]
