"""
config.py — central settings loaded from .env
All other modules import from here, never directly from os.environ.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root (works regardless of where script is run)
ROOT = Path(__file__).parent
load_dotenv(ROOT / ".env")


class Settings:
    # Groq
    GROQ_API_KEY: str  = os.getenv("GROQ_API_KEY", "")
    GROQ_MODEL:   str  = os.getenv("GROQ_MODEL", "llama3-70b-8192")

    # Paths
    DB_PATH:      Path = ROOT / os.getenv("DB_PATH",    "data/ecommerce.db")
    CHROMA_PATH:  Path = ROOT / os.getenv("CHROMA_PATH","data/chroma_db")

    # RAG
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"   # HuggingFace — free, fast, no key needed
    TOP_K_SCHEMAS:   int = 5                      # how many schema chunks to retrieve

    # SQL safety
    MAX_ROWS_RETURNED: int = 500

    def validate(self):
        if not self.GROQ_API_KEY:
            raise EnvironmentError(
                "GROQ_API_KEY not set. Add your key to .env."
            )
        return self


settings = Settings()
