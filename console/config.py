from __future__ import annotations
import os
from pathlib import Path
from dotenv import load_dotenv

# Load from .env if present
load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

PORT = int(os.getenv("PORT", "8000"))
HOST = os.getenv("HOST", "0.0.0.0")
CONSOLE_ENV = os.getenv("CONSOLE_ENV", "development")

DATABASE_PATH = Path(os.getenv("DATABASE_PATH", str(BASE_DIR / "data" / "console.db")))
DOCS_DIR = Path(os.getenv("DOCS_DIR", str(BASE_DIR / "data" / "docs")))
POLICIES_PATH = Path(os.getenv("POLICIES_PATH", str(BASE_DIR / "policies.yaml")))
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# Ensure required runtime directories exist
DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
DOCS_DIR.mkdir(parents=True, exist_ok=True)
(DOCS_DIR / "versions").mkdir(parents=True, exist_ok=True)
