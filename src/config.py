"""
Configuration Management for ISE
All API keys are loaded from .env file for security
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Base Paths
BASE_DIR = Path(__file__).parent.parent  # Project root (one level up from src/)
DATA_DIR = BASE_DIR / "data"
CHROMA_DIR = DATA_DIR / "chroma"
UPLOADS_DIR = DATA_DIR / "uploads"

# LLM API Keys (Loaded from .env file)
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
THUDM_API_KEY = os.getenv("THUDM_API_KEY")
CLAUDE_API_KEY = os.getenv("CLAUDE_API_KEY")
CEREBRAS_API_KEY = os.getenv("CEREBRAS_API_KEY")

# LLM API Endpoints
DEEPSEEK_API_URL = "https://api.deepseek.com/v1/chat/completions"
DEEPSEEK_MODEL = "deepseek-chat"
THUDM_API_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
THUDM_MODEL = "glm-4"
CLAUDE_API_URL = "https://api.anthropic.com/v1/messages"
CLAUDE_MODEL = "claude-3-haiku-20240307"  # Updated to use Claude 3 Haiku (available with current API key)
CEREBRAS_API_URL = "https://api.cerebras.ai/v1/chat/completions"
CEREBRAS_MODEL = os.getenv("CEREBRAS_MODEL", "gpt-oss-120b")
USE_CEREBRAS = os.getenv("USE_CEREBRAS", "False").lower() == "true"

# External API Keys (Loaded from .env file)
WEATHER_API_KEY = os.getenv("WEATHER_API_KEY")
FINANCE_API_KEY = os.getenv("FINANCE_API_KEY")
TRANSPORTATION_API_KEY = os.getenv("TRANSPORTATION_API_KEY")

# API Endpoints
WEATHER_API_URL = "https://api.openweathermap.org/data/2.5/weather"
FINANCE_API_URL = "https://www.alphavantage.co/query"
# Note: FlightAware requires paid API - using mock data for demo

# Web Search Settings
WEB_SEARCH_ENGINE = "duckduckgo"  # Options: "duckduckgo", "serpapi"
SERPAPI_KEY = os.getenv("SERPAPI_KEY")  # Loaded from .env file
WEB_SEARCH_MAX_RESULTS = 5

# Image Upload & Search Settings
IMGBB_API_KEY = os.getenv("IMGBB_API_KEY")  # For temporary image hosting (for Google Lens via SerpAPI)

# Navigation/Routing Settings
OPENROUTESERVICE_API_KEY = os.getenv("OPENROUTESERVICE_API_KEY")  # Free tier: 2000 requests/day
OPENROUTESERVICE_API_URL = "https://api.openrouteservice.org/v2"

# Embedding Model (SentenceTransformers)
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

# CrossEncoder for Reranking
RERANKER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"

# Cache Settings
CACHE_TTL = 3600  # 1 hour cache for API results
LLM_CACHE_TTL = 7200  # 2 hours cache for LLM responses (longer TTL for stable responses)
QUERY_RESULT_CACHE_TTL = 1800  # 30 minutes cache for complete query results
LLM_CACHE_MAXSIZE = 500  # Maximum number of cached LLM responses
QUERY_CACHE_MAXSIZE = 200  # Maximum number of cached query results

# Server Settings
HOST = "0.0.0.0"
PORT = 8000
DEBUG = True
