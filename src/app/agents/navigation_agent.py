"""
Navigation Agent - Google Maps and Navigation

Handles place search, place details, and route calculation using real APIs.
Wraps MapsAPI (Google Maps via SerpAPI) and TransportationAPI (OpenRouteService).

CRITICAL: NO mock data - all results from actual API calls
"""
from typing import Dict, Any, List
from .base import AgentBase, AgentResult
from ..services.maps_api import MapsAPI
from ..services.transportation_api import TransportationAPI


class NavigationAgent(AgentBase):
    """
    Navigation and maps agent using real Google Maps and OpenRouteService APIs

    Capabilities:
    - Place search (Google Maps via SerpAPI)
    - Place details (Google Maps via SerpAPI)
    - Route calculation (OpenRouteService)
    - Directions between locations

    CRITICAL: NO mock data allowed - all results from real APIs
    """

    def __init__(self, maps_api: MapsAPI = None, transportation_api: TransportationAPI = None):
        super().__init__()
        self.maps_api = maps_api or MapsAPI()
        self.transportation_api = transportation_api or TransportationAPI()

    @property
    def agent_name(self) -> str:
        return "NavigationAgent"

    @property
    def agent_type(self) -> str:
        return "tool"

    @property
    def capabilities(self) -> List[str]:
        return [
            "place_search",
            "place_details",
            "route_calculation",
            "navigation",
            "directions"
        ]

    async def execute(self, input_data: Dict[str, Any]) -> AgentResult:
        """
        Execute navigation/maps query

        Args:
            input_data: {
                "action": "search"|"details"|"navigate",
                "query": str (for search),
                "place_id": str (for details),
                "start_location": str (for navigate),
                "end_location": str (for navigate),
                "mode": str (for navigate, default="driving-car"),
                "location": str (optional, for search filtering)
            }

        Returns:
            AgentResult with real navigation/maps data from API
        """
        try:
            self.validate_input(input_data)

            action = input_data.get("action", "search")

            print(f"🗺️  NavigationAgent executing action: {action}")

            # Route to appropriate handler
            if action == "search":
                results = await self._handle_place_search(input_data)
            elif action == "details":
                results = await self._handle_place_details(input_data)
            elif action == "navigate":
                results = await self._handle_navigation(input_data)
            else:
                return AgentResult(
                    agent_name=self.agent_name,
                    success=False,
                    data=[],
                    has_real_data=False,
                    error=f"Invalid action: {action}. Must be 'search', 'details', or 'navigate'",
                    metadata={"action": action}
                )

            # Verify results are real data
            if not results:
                return AgentResult(
                    agent_name=self.agent_name,
                    success=False,
                    data=[],
                    has_real_data=False,
                    error=f"No results returned from API for action: {action}",
                    metadata={"action": action, "input": input_data}
                )

            # Verify data is not mock
            if not self.verify_real_data(results):
                return AgentResult(
                    agent_name=self.agent_name,
                    success=False,
                    data=[],
                    has_real_data=False,
                    error=f"Navigation API returned mock/test data - not allowed",
                    metadata={"action": action, "input": input_data}
                )

            result = AgentResult(
                agent_name=self.agent_name,
                success=True,
                data=results,
                has_real_data=True,
                metadata={
                    "action": action,
                    "num_results": len(results) if isinstance(results, list) else 1
                }
            )

            self.execution_history.append(result)
            print(f"✅ NavigationAgent completed: {action}")

            return result

        except Exception as e:
            return self.handle_error(e, input_data)

    async def _handle_place_search(self, input_data: Dict[str, Any]) -> List[Dict]:
        """
        Search for places using Google Maps

        Args:
            input_data: Must contain "query", optionally "location"

        Returns:
            List of places from Google Maps API
        """
        query = input_data.get("query")
        if not query:
            raise ValueError("Place search requires 'query' field")

        location = input_data.get("location")

        print(f"🔍 Searching places: {query}" + (f" in {location}" if location else ""))

        # Use MapsAPI for place search
        places = self.maps_api.search_places(query=query, location=location)

        # Filter out mock data
        real_places = [p for p in places if not self._is_mock_data(p)]

        if not real_places and places:
            # All results were mock data
            raise ValueError("Google Maps API returned only mock data - check API configuration")

        return real_places

    async def _handle_place_details(self, input_data: Dict[str, Any]) -> Dict:
        """
        Get detailed information about a specific place

        Args:
            input_data: Must contain "place_id"

        Returns:
            Place details from Google Maps API
        """
        place_id = input_data.get("place_id")
        if not place_id:
            raise ValueError("Place details requires 'place_id' field")

        print(f"📍 Getting details for place: {place_id}")

        # Use MapsAPI for place details
        details = self.maps_api.get_place_details(place_id=place_id)

        # Check for mock data
        if self._is_mock_data(details):
            raise ValueError("Google Maps API returned mock data - check API configuration")

        return [details]  # Return as list for consistency

    async def _handle_navigation(self, input_data: Dict[str, Any]) -> Dict:
        """
        Calculate route between two locations

        Args:
            input_data: Must contain "start_location" and "end_location",
                       optionally "mode" (default="driving-car")

        Returns:
            Route information from OpenRouteService API
        """
        start_location = input_data.get("start_location")
        end_location = input_data.get("end_location")

        if not start_location or not end_location:
            raise ValueError("Navigation requires 'start_location' and 'end_location' fields")

        mode = input_data.get("mode", "driving-car")

        print(f"🧭 Calculating route: {start_location} → {end_location} ({mode})")

        # Use TransportationAPI for route calculation
        route = self.transportation_api.get_navigation(
            start_location=start_location,
            end_location=end_location,
            mode=mode
        )

        # Check for mock data
        if self._is_mock_data(route):
            raise ValueError("Navigation API returned mock data - check API configuration")

        return [route]  # Return as list for consistency

    def _is_mock_data(self, data: Any) -> bool:
        """
        Check if data is mock/test data

        Args:
            data: Data to check (dict or list)

        Returns:
            True if mock data detected, False if real
        """
        if not data:
            return False

        # Check source field
        if isinstance(data, dict):
            source = data.get("source", "")
            if source in ["mock_data", "test_data", "fake_data", "mock"]:
                return True

            # Check for error with mock fallback
            if "error" in data and "mock" in str(data.get("message", "")).lower():
                return True

        # Check for mock indicators in the data
        import json
        data_str = json.dumps(data).lower() if not isinstance(data, str) else data.lower()

        mock_indicators = ["mock_data", "test_data", "mock_place", "mock street", "mock city"]

        for indicator in mock_indicators:
            if indicator in data_str:
                return True

        return False

    def validate_input(self, input_data: Dict[str, Any]) -> bool:
        """Validate navigation agent input"""
        super().validate_input(input_data)

        action = input_data.get("action", "search")

        if action not in ["search", "details", "navigate"]:
            raise ValueError(f"Invalid action: {action}. Must be 'search', 'details', or 'navigate'")

        # Validate based on action
        if action == "search":
            if "query" not in input_data:
                raise ValueError("Action 'search' requires 'query' field")
            if not isinstance(input_data["query"], str) or not input_data["query"].strip():
                raise ValueError("Query must be a non-empty string")

        elif action == "details":
            if "place_id" not in input_data:
                raise ValueError("Action 'details' requires 'place_id' field")
            if not isinstance(input_data["place_id"], str) or not input_data["place_id"].strip():
                raise ValueError("place_id must be a non-empty string")

        elif action == "navigate":
            if "start_location" not in input_data or "end_location" not in input_data:
                raise ValueError("Action 'navigate' requires 'start_location' and 'end_location' fields")
            if not isinstance(input_data["start_location"], str) or not input_data["start_location"].strip():
                raise ValueError("start_location must be a non-empty string")
            if not isinstance(input_data["end_location"], str) or not input_data["end_location"].strip():
                raise ValueError("end_location must be a non-empty string")

            # Validate mode if provided
            if "mode" in input_data:
                valid_modes = ["driving-car", "cycling-regular", "foot-walking"]
                if input_data["mode"] not in valid_modes:
                    raise ValueError(f"Invalid mode: {input_data['mode']}. Must be one of {valid_modes}")

        return True
