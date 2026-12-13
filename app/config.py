import os
from pathlib import Path

DATABASE_PATH = os.getenv("DATABASE_PATH", "data/agent.db")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
Path(DATABASE_PATH).parent.mkdir(parents=True, exist_ok=True)
