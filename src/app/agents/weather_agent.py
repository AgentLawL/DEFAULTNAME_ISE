"""
Weather Agent - Get weather information using OpenWeatherMap API

CRITICAL: Uses real OpenWeatherMap API, no mock data (unless API key not configured)
"""
from typing import Dict, Any, List
from .base import AgentBase, AgentResult
from ..services.weather_api import WeatherAPI


class WeatherAgent(AgentBase):
    """
    Agent for fetching weather information

    Capabilities:
    - Current weather for any city
    - Weather forecasts (up to 5 days with free API)
    - Historical weather (requires premium API, falls back to mock)
    - Supports date parsing (today, tomorrow, yesterday, specific dates)
    """

    def __init__(self, weather_api: WeatherAPI = None):
        super().__init__()
        self.weather_api = weather_api or WeatherAPI()

    @property
    def agent_name(self) -> str:
        return "WeatherAgent"

    @property
    def agent_type(self) -> str:
        return "tool"

    @property
    def capabilities(self) -> List[str]:
        return [
            "get_current_weather",
            "get_weather_forecast",
            "parse_weather_queries",
            "support_multiple_cities"
        ]

    async def execute(self, input_data: Dict[str, Any]) -> AgentResult:
        """
        Execute weather query

        Input format:
        {
            "city": "Tokyo",              # Required: City name
            "date": "today",              # Optional: Date string (default: current)
            "units": "metric",            # Optional: "metric" or "imperial"
            "query": "weather in Tokyo"   # Optional: Original query for context
        }

        Returns:
            AgentResult with weather data from OpenWeatherMap API
        """
        try:
            self.validate_input(input_data)

            # Extract parameters
            city = input_data.get("city")
            date = input_data.get("date", None)  # None = current weather
            units = input_data.get("units", "metric")
            query = input_data.get("query", f"weather in {city}")

            if not city:
                raise ValueError("'city' parameter is required")

            print(f"🌤️  WeatherAgent fetching weather for: {city}" +
                  (f" on {date}" if date else " (current)"))

            # Fetch weather data from OpenWeatherMap API
            weather_data = self.weather_api.get_weather(
                city=city,
                date=date,
                units=units
            )

            if not weather_data:
                raise ValueError(f"No weather data returned for {city}")

            # Check if data is real or mock
            has_real_data = weather_data[0].get("source") != "mock_data"

            result = AgentResult(
                agent_name=self.agent_name,
                success=True,
                data=weather_data,
                has_real_data=has_real_data,
                metadata={
                    "city": city,
                    "date": date,
                    "units": units,
                    "query": query,
                    "data_source": "openweathermap" if has_real_data else "mock"
                }
            )

            self.execution_history.append(result)
            print(f"✅ WeatherAgent retrieved weather data " +
                  f"({'real API' if has_real_data else 'mock data'})")

            return result

        except Exception as e:
            print(f"❌ WeatherAgent error: {str(e)}")
            return self.handle_error(e, input_data)

    def validate_input(self, input_data: Dict[str, Any]) -> bool:
        """Validate input parameters"""
        super().validate_input(input_data)

        if "city" not in input_data:
            raise ValueError("Input must contain 'city' field")

        if not isinstance(input_data["city"], str):
            raise ValueError("City must be a string")

        if len(input_data["city"].strip()) == 0:
            raise ValueError("City cannot be empty")

        return True

    def get_execution_summary(self) -> Dict[str, Any]:
        """Get execution summary"""
        successful = sum(1 for r in self.execution_history if r.success)
        failed = len(self.execution_history) - successful

        return {
            "agent_name": self.agent_name,
            "total_executions": len(self.execution_history),
            "successful": successful,
            "failed": failed,
            "capabilities": self.capabilities
        }
