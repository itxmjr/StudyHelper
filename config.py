import os
from dotenv import load_dotenv

load_dotenv()

TRIGGER_SUBJECT = os.getenv("TRIGGER_SUBJECT", "HELP")
GMAIL_IMAP_HOST = os.getenv("GMAIL_IMAP_HOST", "imap.gmail.com")
GMAIL_IMAP_PORT = int(os.getenv("GMAIL_IMAP_PORT", "993"))
GMAIL_USERNAME = os.getenv("GMAIL_USERNAME", "")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD", "")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
NVIDIA_NIM_API_KEY = os.getenv("NVIDIA_NIM_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
OLLAMA_CLOUD_API_KEY = os.getenv("OLLAMA_CLOUD_API_KEY", "")
OLLAMA_CLOUD_BASE_URL = os.getenv("OLLAMA_CLOUD_BASE_URL", "https://ollama.com/v1")

PREFERRED_MODELS = [m.strip() for m in os.getenv("PREFERRED_MODELS", "nim,ollamacloud,gemini,anthropic").split(",")]
NIM_MODELS = [m.strip() for m in os.getenv(
    "NIM_MODELS",
    "minimaxai/minimax-m2.7,minimaxai/minimax-m2.5,google/gemma-4-31b-it"
).split(",")]
OLLAMA_CLOUD_MODEL = os.getenv("OLLAMA_CLOUD_MODEL", "minimax-m2.7")
GEMINI_MODELS = [m.strip() for m in os.getenv(
    "GEMINI_MODELS",
    "gemma-4-31b-it,gemini-2.0-flash"
).split(",")]
MAX_TOKENS = int(os.getenv("MAX_TOKENS", "4096"))
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.7"))

POLL_INTERVAL_SECONDS = int(os.getenv("POLL_INTERVAL_SECONDS", "30"))
