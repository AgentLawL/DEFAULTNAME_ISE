"""
Weather API - OpenWeatherMap integration with historical and forecast data
"""
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from ... import config
from .api_client import APIClient

class WeatherAPI(APIClient):
    """OpenWeatherMap API client with date support"""

    def __init__(self):
        super().__init__()
        self.api_key = config.WEATHER_API_KEY
        self.base_url = config.WEATHER_API_URL
        self.forecast_url = "https://api.openweathermap.org/data/2.5/forecast"
        self.history_url = "https://api.openweathermap.org/data/2.5/onecall/timemachine"

        if self.api_key == "YOUR_WEATHER_KEY":
            print("⚠️  Weather API key not configured - using mock data")
            self.use_mock = True
        else:
            self.use_mock = False

    def get_weather(self, city: str, date: Optional[str] = None, units: str = "metric") -> List[Dict]:
        """
        Get weather for a city on a specific date

        Args:
            city: City name (e.g., "Tokyo", "Beijing")
            date: Date string (e.g., "2024-01-15", "tomorrow", "yesterday"). None for current weather.
            units: Temperature units ("metric" or "imperial")

        Returns:
            List[Dict]: Formatted weather results
        """
        # Parse date
        target_date = self._parse_date(date) if date else None

        if self.use_mock:
            return self._get_mock_weather(city, target_date)

        try:
            if target_date is None:
                # Current weather
                return self._get_current_weather(city, units)
            elif target_date < datetime.now():
                # Historical weather
                return self._get_historical_weather(city, target_date, units)
            else:
                # Forecast
                return self._get_forecast_weather(city, target_date, units)

        except Exception as e:
            # Fallback to mock on error
            return [{
                "type": "weather",
                "error": str(e),
                "message": f"Could not fetch weather for {city}. Using mock data.",
                **self._get_mock_weather(city, target_date)[0]
            }]

    def _get_current_weather(self, city: str, units: str) -> List[Dict]:
        """Get current weather"""
        params = {
            "q": city,
            "appid": self.api_key,
            "units": units
        }

        data = self._make_request(self.base_url, params=params)

        return [{
            "type": "weather",
            "city": data.get("name", city),
            "country": data["sys"].get("country", ""),
            "date": datetime.now().strftime("%Y-%m-%d"),
            "time": "current",
            "temperature": data["main"]["temp"],
            "feels_like": data["main"]["feels_like"],
            "description": data["weather"][0]["description"],
            "humidity": data["main"]["humidity"],
            "wind_speed": data["wind"]["speed"],
            "units": units
        }]

    def _get_historical_weather(self, city: str, date: datetime, units: str) -> List[Dict]:
        """Get historical weather (mock for free API)"""
        # Note: Historical weather requires paid OpenWeatherMap subscription
        # Using mock data for demonstration
        return self._get_mock_weather(city.title(), date)

    def _get_forecast_weather(self, city: str, date: datetime, units: str) -> List[Dict]:
        """Get weather forecast"""
        try:
            params = {
                "q": city,
                "appid": self.api_key,
                "units": units
            }

            data = self._make_request(self.forecast_url, params=params)

            # Find forecast closest to target date
            target_timestamp = date.timestamp()
            closest_forecast = None
            min_diff = float('inf')

            for forecast in data.get("list", []):
                forecast_time = forecast["dt"]
                diff = abs(forecast_time - target_timestamp)
                if diff < min_diff:
                    min_diff = diff
                    closest_forecast = forecast

            if closest_forecast:
                return [{
                    "type": "weather_forecast",
                    "city": data["city"]["name"],
                    "country": data["city"]["country"],
                    "date": date.strftime("%Y-%m-%d"),
                    "time": datetime.fromtimestamp(closest_forecast["dt"]).strftime("%H:%M"),
                    "temperature": closest_forecast["main"]["temp"],
                    "feels_like": closest_forecast["main"]["feels_like"],
                    "description": closest_forecast["weather"][0]["description"],
                    "humidity": closest_forecast["main"]["humidity"],
                    "wind_speed": closest_forecast["wind"]["speed"],
                    "units": units,
                    "is_forecast": True
                }]
            else:
                return self._get_mock_weather(city, date)

        except Exception as e:
            return self._get_mock_weather(city, date)

    def _parse_date(self, date_str: str) -> datetime:
        """
        Parse date string to datetime object

        Supports formats:
        - "2024-01-15", "2024/01/15"
        - "tomorrow", "yesterday"
        - "next monday", "last friday"
        - "3 days ago", "in 5 days"
        """
        date_str_lower = date_str.lower().strip()
        today = datetime.now().replace(hour=12, minute=0, second=0, microsecond=0)

        # Relative dates
        if date_str_lower == "today":
            return today
        elif date_str_lower == "tomorrow":
            return today + timedelta(days=1)
        elif date_str_lower == "yesterday":
            return today - timedelta(days=1)

        # X days ago/from now
        import re
        match = re.match(r'(\d+)\s+days?\s+ago', date_str_lower)
        if match:
            days = int(match.group(1))
            return today - timedelta(days=days)

        match = re.match(r'in\s+(\d+)\s+days?', date_str_lower)
        if match:
            days = int(match.group(1))
            return today + timedelta(days=days)

        # Try parsing as date string
        for fmt in ["%Y-%m-%d", "%Y/%m/%d", "%m/%d/%Y", "%d/%m/%Y"]:
            try:
                return datetime.strptime(date_str, fmt)
            except ValueError:
                continue

        # Default to today if parsing fails
        return today

    def _get_mock_weather(self, city: str, date: Optional[datetime] = None) -> List[Dict]:
        """Mock weather data for testing"""
        mock_data = {
            "beijing": {"temp": 12, "desc": "Partly cloudy"},
            "tokyo": {"temp": 18, "desc": "Clear sky"},
            "shanghai": {"temp": 15, "desc": "Light rain"},
            "new york": {"temp": 8, "desc": "Overcast"},
            "london": {"temp": 10, "desc": "Foggy"},
        }

        city_lower = city.lower()
        data = mock_data.get(city_lower, {"temp": 20, "desc": "Sunny"})

        # Adjust temperature based on date (simulate seasonal variation)
        if date:
            days_diff = (date - datetime.now()).days
            temp_variation = (days_diff % 30) - 15  # Add some variation
            data["temp"] += temp_variation * 0.3

            date_str = date.strftime("%Y-%m-%d")
            time_str = date.strftime("%H:%M")

            # Determine if forecast or historical
            is_future = date > datetime.now()
        else:
            date_str = datetime.now().strftime("%Y-%m-%d")
            time_str = "current"
            is_future = False

        result = {
            "type": "weather_forecast" if is_future else "weather",
            "city": city.title(),
            "date": date_str,
            "time": time_str,
            "temperature": round(data["temp"], 1),
            "description": data["desc"],
            "humidity": 65,
            "wind_speed": 5.2,
            "units": "metric",
            "source": "mock_data"
        }

        if is_future:
            result["is_forecast"] = True

        return [result]
