"""
Source Selection - Intelligent routing to RAG/API/Web
"""
from .llm_service import LLMService
from typing import Tuple

class SourceSelector:
    """Decides which data source to use for a query"""

    def __init__(self):
        self.llm = LLMService()

    def select_source(self, query: str) -> Tuple[str, str]:
        """
        Determine best data source for query

        Args:
            query: User search query

        Returns:
            Tuple[str, str]: (source_type, api_category)
                - source_type: "rag", "api", or "web"
                - api_category: "weather", "finance", "transportation", "navigation", "maps", or "none"
        """
        # Step 1: Check if needs local RAG (private documents)
        needs_rag = self._check_rag_needed(query)
        if needs_rag:
            return ("rag", "none")

        # Step 2: Check if needs external API
        api_category = self._detect_api_type(query)
        if api_category != "none":
            return ("api", api_category)

        # Step 3: Fallback to web search
        return ("web", "none")

    def _check_rag_needed(self, query: str) -> bool:
        """
        Check if query needs local RAG (private documents)

        Returns True if query asks about:
        - Company internal docs
        - Personal files/notes
        - Previously uploaded documents
        """
        prompt = f"""Does this query require searching through local/private documents (like company files, personal notes, or uploaded PDFs)?

Query: "{query}"

Consider:
- Questions about "my documents", "our company", "the uploaded file" → YES
- General knowledge questions → NO
- Real-time data (weather, stocks) → NO"""

        result = self.llm.classify(prompt, options=["yes", "no"])
        return result == "yes"

    def _detect_api_type(self, query: str) -> str:
        """
        Detect if query needs external API

        Returns:
            str: "weather", "finance", "transportation", "navigation", "maps", or "none"
        """
        prompt = f"""What type of external API does this query need?

Query: "{query}"

Categories:
- weather: Current weather, forecasts, temperature
- finance: Stock prices, market data, company earnings
- transportation: Flight info, train schedules, traffic
- navigation: Directions, route, distance, time between locations, driving/walking instructions
- maps: Search for places, restaurants, businesses, cafes, stores, get place details, reviews, ratings, hours, phone numbers
- none: General questions or web search needed"""

        result = self.llm.classify(
            prompt,
            options=["weather", "finance", "transportation", "navigation", "maps", "none"]
        )
        return result
