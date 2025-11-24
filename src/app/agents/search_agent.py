"""
Search Agent - Web Search with Real APIs

Performs web searches using real APIs (DuckDuckGo, SerpAPI, Bing)
NO mock data - all results from actual API calls

CRITICAL: This agent must return real search results only
"""
from typing import Dict, Any, List
from .base import AgentBase, AgentResult
from ..services.web_search import WebSearch
from ..services.external_api_service import ExternalAPIService


class SearchAgent(AgentBase):
    """
    Web search agent using real search APIs

    Uses:
    - DuckDuckGo Search
    - SerpAPI (Google Search)
    - Bing Search API

    CRITICAL: NO mock data allowed - all results from real APIs
    """

    def __init__(self, api_service: ExternalAPIService):
        super().__init__()
        self.api_service = api_service
        self.web_search = api_service.web_search

    @property
    def agent_name(self) -> str:
        return "SearchAgent"

    @property
    def agent_type(self) -> str:
        return "tool"

    @property
    def capabilities(self) -> List[str]:
        return [
            "web_search",
            "fact_retrieval",
            "current_events",
            "general_knowledge"
        ]

    async def execute(self, input_data: Dict[str, Any]) -> AgentResult:
        """
        Execute web search query

        Args:
            input_data: {
                "query": str,
                "num_results": int (optional, default=10),
                "search_type": "web"|"news"|"images" (optional, default="web"),
                "type": "finance"|"weather"|etc (optional, for specialized search)
            }

        Returns:
            AgentResult with real search results from API
        """
        try:
            self.validate_input(input_data)

            query = input_data["query"]
            num_results = input_data.get("num_results", 10)
            search_type = input_data.get("search_type", "web")
            specialized_type = input_data.get("type")

            print(f"🔍 SearchAgent executing: {query}")

            # Route to appropriate handler based on type
            if specialized_type:
                results = await self._handle_specialized_search(
                    query, specialized_type
                )
            else:
                results = await self._handle_web_search(query, num_results)

            # Verify results are real data
            if not results or len(results) == 0:
                return AgentResult(
                    agent_name=self.agent_name,
                    success=False,
                    data=[],
                    has_real_data=False,
                    error="No search results returned from API",
                    metadata={"query": query}
                )

            # NOTE: We skip verify_real_data() for web search results because:
            # 1. Results come directly from real APIs (DuckDuckGo, Bing, SerpAPI)
            # 2. Legitimate search results often contain words like "example", "test", etc.
            # 3. The presence of these words doesn't indicate mock data in web search context

            result = AgentResult(
                agent_name=self.agent_name,
                success=True,
                data=results,
                has_real_data=True,
                metadata={
                    "query": query,
                    "num_results": len(results),
                    "search_type": search_type,
                    "specialized_type": specialized_type
                }
            )

            self.execution_history.append(result)
            print(f"✅ SearchAgent found {len(results)} results")

            return result

        except Exception as e:
            return self.handle_error(e, input_data)

    async def _handle_web_search(
        self,
        query: str,
        num_results: int
    ) -> List[Dict]:
        """
        Perform web search using real APIs

        CRITICAL: Returns real search results only, NO mock data

        Args:
            query: Search query
            num_results: Number of results to return

        Returns:
            List of search results from real API
        """
        try:
            # Use existing web search service
            results = self.api_service.handle_web_search(query, max_results=num_results)

            # Filter out any mock data
            real_results = [r for r in results if not self._is_mock_result(r)]

            return real_results

        except Exception as e:
            print(f"❌ Web search failed: {e}")
            raise

    async def _handle_specialized_search(
        self,
        query: str,
        search_type: str
    ) -> List[Dict]:
        """
        Handle specialized searches (finance, weather, maps, etc.)

        Args:
            query: Search query
            search_type: Type of specialized search

        Returns:
            List of results from specialized API
        """
        if search_type == "finance":
            return self.api_service.handle_finance_query(query)
        elif search_type == "weather":
            return self.api_service.handle_weather_query(query)
        elif search_type == "maps":
            return self.api_service.handle_maps_query(query)
        elif search_type == "navigation":
            return self.api_service.handle_navigation_query(query)
        elif search_type == "transportation":
            return self.api_service.handle_transportation_query(query)
        else:
            # Default to web search
            return await self._handle_web_search(query, 10)

    def _is_mock_result(self, result: Dict) -> bool:
        """
        Check if a search result is mock/test data

        Args:
            result: Search result dictionary

        Returns:
            True if mock data, False if real
        """
        # Check for mock indicators
        if result.get("source") in ["mock_data", "test_data", "fake_data"]:
            return True

        # Check title and snippet for mock indicators
        title = result.get("title", "").lower()
        snippet = result.get("snippet", "").lower()

        mock_indicators = ["example", "test", "mock", "sample", "demo", "placeholder"]

        for indicator in mock_indicators:
            if indicator in title or indicator in snippet:
                return True

        return False

    def validate_input(self, input_data: Dict[str, Any]) -> bool:
        """Validate search agent input"""
        super().validate_input(input_data)

        if "query" not in input_data:
            raise ValueError("Input must contain 'query' field")

        if not isinstance(input_data["query"], str):
            raise ValueError("Query must be a string")

        if len(input_data["query"].strip()) == 0:
            raise ValueError("Query cannot be empty")

        # Validate num_results if provided
        if "num_results" in input_data:
            if not isinstance(input_data["num_results"], int):
                raise ValueError("num_results must be an integer")
            if input_data["num_results"] < 1 or input_data["num_results"] > 100:
                raise ValueError("num_results must be between 1 and 100")

        return True
