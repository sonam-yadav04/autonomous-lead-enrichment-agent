
import os
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

# Groq LLM settings
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

# Browser settings
BROWSER_TIMEOUT = 30000  
MAX_PAGES_PER_DOMAIN = 5
MAX_TEXT_LENGTH = 15000


LOG_LEVEL = "INFO"
