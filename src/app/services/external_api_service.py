"""
External API Service - Unified interface for all external APIs
"""
from typing import Dict, List
from .weather_api import WeatherAPI
from .finance_api import FinanceAPI
from .transportation_api import TransportationAPI
from .web_search import WebSearch
from .maps_api import MapsAPI
from ..services.llm_service import LLMService

class ExternalAPIService:
    """Unified service for external API calls"""

    def __init__(self):
        self.weather = WeatherAPI()
        self.finance = FinanceAPI()
        self.transportation = TransportationAPI()
        self.web_search = WebSearch()
        self.maps = MapsAPI()
        self.llm = LLMService()
        print("External API Service initialized")

    def handle_weather_query(self, query: str) -> List[Dict]:
        """
        Extract city and date, then fetch weather

        Args:
            query: User query about weather

        Returns:
            List[Dict]: Weather results
        """
        # Extract city name
        city = self._extract_city(query)

        if not city:
            return [{
                "type": "weather",
                "error": "Could not identify city in query",
                "query": query
            }]

        # Extract date from query
        date = self._extract_date(query)

        return self.weather.get_weather(city, date=date)

    def handle_finance_query(self, query: str) -> List[Dict]:
        """
        Extract stock symbol(s) and fetch data
        Supports single stock queries and stock comparisons

        Args:
            query: User query about stocks/finance

        Returns:
            List[Dict]: Finance results
        """
        # Check if this is a comparison query
        if self._is_stock_comparison(query):
            symbols = self._extract_multiple_stock_symbols(query)
            if len(symbols) >= 2:
                print(f"💰 Stock comparison detected: {symbols}")
                return self.finance.get_multiple_quotes(symbols)
            elif len(symbols) == 1:
                # Single symbol found, fall back to normal query
                return self.finance.get_stock_quote(symbols[0])
            else:
                return [{
                    "type": "finance",
                    "error": "Could not identify stock symbols for comparison",
                    "query": query
                }]
        else:
            # Single stock query
            symbol = self._extract_stock_symbol(query)

            if not symbol:
                return [{
                    "type": "finance",
                    "error": "Could not identify stock symbol in query",
                    "query": query
                }]

            return self.finance.get_stock_quote(symbol)

    def handle_transportation_query(self, query: str) -> List[Dict]:
        """
        Extract route and fetch transportation info

        Args:
            query: User query about flights/trains

        Returns:
            List[Dict]: Transportation results
        """
        query_lower = query.lower()

        # Detect type
        if "flight" in query_lower or "fly" in query_lower:
            origin, destination = self._extract_airports(query)
            if origin and destination:
                return self.transportation.get_flight_info(origin, destination)
            else:
                return self.transportation.get_flight_info("SFO", "LAX")

        elif "train" in query_lower:
            route = self._extract_train_route(query)
            return self.transportation.get_train_schedule(route)

        else:
            return [{
                "type": "transportation",
                "error": "Could not determine transportation type",
                "query": query
            }]

    def handle_navigation_query(self, query: str) -> List[Dict]:
        """
        Extract locations and fetch navigation/routing information

        Args:
            query: User query about directions/navigation/routing

        Returns:
            List[Dict]: Navigation results with distance, time, and directions
        """
        query_lower = query.lower()

        # Extract start and end locations
        start, end = self._extract_locations(query)

        if not start or not end:
            return [{
                "type": "navigation",
                "error": "Could not extract both start and end locations from query",
                "query": query,
                "hint": "Try phrasing like: 'directions from Beijing to Shanghai' or 'navigate from Times Square to Central Park'"
            }]

        # Determine transportation mode
        mode = "driving-car"  # Default
        if "walk" in query_lower or "walking" in query_lower or "foot" in query_lower:
            mode = "foot-walking"
        elif "bike" in query_lower or "cycling" in query_lower or "bicycle" in query_lower:
            mode = "cycling-regular"
        elif "drive" in query_lower or "driving" in query_lower or "car" in query_lower:
            mode = "driving-car"

        # Get navigation info
        result = self.transportation.get_navigation(start, end, mode)

        return [result]

    def _extract_city(self, query: str) -> str:
        """Extract city name from query"""
        # Common city patterns
        cities = ["beijing", "tokyo", "shanghai", "new york", "london", "paris",
                  "san francisco", "los angeles", "chicago", "seattle"]

        query_lower = query.lower()
        for city in cities:
            if city in query_lower:
                return city.title()

        # Try LLM extraction (fallback)
        try:
            prompt = f"Extract the city name from this query. Return ONLY the city name: \"{query}\""
            city = self.llm.chat(prompt, temperature=0.0, max_tokens=20)
            return city.strip()
        except:
            return "Beijing"  # Default

    def _extract_stock_symbol(self, query: str) -> str:
        """Extract stock symbol from query"""
        # Common stock symbols and company names
        symbol_map = {
            "nvidia": "NVDA",
            "nvda": "NVDA",
            "amd": "AMD",
            "apple": "AAPL",
            "aapl": "AAPL",
            "microsoft": "MSFT",
            "msft": "MSFT",
            "google": "GOOGL",
            "googl": "GOOGL",
            "tesla": "TSLA",
            "tsla": "TSLA",
        }

        query_lower = query.lower()
        for key, symbol in symbol_map.items():
            if key in query_lower:
                return symbol

        # Try to find uppercase ticker symbols (3-5 chars)
        import re
        matches = re.findall(r'\b[A-Z]{2,5}\b', query)
        if matches:
            return matches[0]

        # Don't default to any symbol - return None if we can't find one
        return None

    def _is_stock_comparison(self, query: str) -> bool:
        """
        Detect if query is asking for stock comparison

        Args:
            query: User query

        Returns:
            bool: True if comparison query detected
        """
        query_lower = query.lower()

        # Keywords that indicate comparison
        comparison_keywords = [
            "compare", "comparison", "versus", "vs", "vs.",
            "and", "both", "between", "which is better",
            "difference between", "compare to", "compared to"
        ]

        return any(keyword in query_lower for keyword in comparison_keywords)

    def _extract_multiple_stock_symbols(self, query: str) -> List[str]:
        """
        Extract multiple stock symbols from comparison query

        Args:
            query: User query about stock comparison

        Returns:
            List[str]: List of stock symbols
        """
        import re

        # Common stock symbols and company names
        symbol_map = {
            "nvidia": "NVDA",
            "nvda": "NVDA",
            "amd": "AMD",
            "apple": "AAPL",
            "aapl": "AAPL",
            "microsoft": "MSFT",
            "msft": "MSFT",
            "google": "GOOGL",
            "googl": "GOOGL",
            "alphabet": "GOOGL",
            "tesla": "TSLA",
            "tsla": "TSLA",
            "amazon": "AMZN",
            "amzn": "AMZN",
            "meta": "META",
            "facebook": "META",
            "intel": "INTC",
            "intc": "INTC",
        }

        query_lower = query.lower()
        found_symbols = []

        # Extract all matching symbols/companies from query
        for key, symbol in symbol_map.items():
            if key in query_lower and symbol not in found_symbols:
                found_symbols.append(symbol)

        # Also try to find uppercase ticker symbols (3-5 chars)
        ticker_matches = re.findall(r'\b([A-Z]{2,5})\b', query)
        for ticker in ticker_matches:
            if ticker not in found_symbols and len(ticker) >= 2 and len(ticker) <= 5:
                found_symbols.append(ticker)

        return found_symbols

    def _extract_airports(self, query: str) -> tuple:
        """Extract origin and destination airports"""
        # Common airport codes
        airports = {
            "sfo": "SFO", "lax": "LAX", "jfk": "JFK", "ord": "ORD",
            "atl": "ATL", "dfw": "DFW", "den": "DEN", "sea": "SEA"
        }

        query_upper = query.upper()
        found = []

        for code in airports.keys():
            if code.upper() in query_upper:
                found.append(airports[code])

        if len(found) >= 2:
            return found[0], found[1]
        elif len(found) == 1:
            return found[0], "LAX"
        else:
            return "SFO", "LAX"

    def _extract_train_route(self, query: str) -> str:
        """Extract train route from query"""
        # Simple pattern matching
        if "boston" in query.lower() and "nyc" in query.lower():
            return "Boston to NYC"
        elif "boston" in query.lower() and "new york" in query.lower():
            return "Boston to New York"
        else:
            return "Boston to NYC"  # Default

    def _extract_date(self, query: str) -> str:
        """
        Extract date information from query

        Args:
            query: User query

        Returns:
            Date string or None
        """
        import re
        query_lower = query.lower()

        # Check for common date keywords
        date_keywords = {
            "today": "today",
            "tomorrow": "tomorrow",
            "yesterday": "yesterday",
        }

        for keyword, value in date_keywords.items():
            if keyword in query_lower:
                return value

        # Check for "X days ago" or "in X days"
        match = re.search(r'(\d+)\s+days?\s+ago', query_lower)
        if match:
            return f"{match.group(1)} days ago"

        match = re.search(r'in\s+(\d+)\s+days?', query_lower)
        if match:
            return f"in {match.group(1)} days"

        # Check for specific dates (YYYY-MM-DD or MM/DD/YYYY)
        match = re.search(r'\d{4}-\d{2}-\d{2}', query)
        if match:
            return match.group(0)

        match = re.search(r'\d{1,2}/\d{1,2}/\d{4}', query)
        if match:
            return match.group(0)

        # Check for month names
        months = ['january', 'february', 'march', 'april', 'may', 'june',
                 'july', 'august', 'september', 'october', 'november', 'december']
        for i, month in enumerate(months, 1):
            if month in query_lower:
                # Try to extract day number
                match = re.search(rf'{month}\s+(\d{{1,2}})', query_lower)
                if match:
                    day = match.group(1)
                    from datetime import datetime
                    current_year = datetime.now().year
                    return f"{current_year}-{i:02d}-{int(day):02d}"

        # No date found
        return None

    def _extract_locations(self, query: str) -> tuple:
        """
        Extract start and end locations from navigation query

        Args:
            query: Navigation query

        Returns:
            tuple: (start_location, end_location)
        """
        import re

        # Pattern 1: "from X to Y" (most common, high priority)
        match = re.search(r'from\s+(.+?)\s+to\s+(.+?)(?:\s+by|\s+via|\s+using|$)', query, re.IGNORECASE)
        if match:
            start = match.group(1).strip()
            end = match.group(2).strip()
            return (start, end)

        # Pattern 2: "travel from X to Y" or "route from X to Y"
        match = re.search(r'(?:travel|route|get|go)\s+from\s+(.+?)\s+to\s+(.+?)(?:\s+by|\s+via|$)', query, re.IGNORECASE)
        if match:
            start = match.group(1).strip()
            end = match.group(2).strip()
            return (start, end)

        # Pattern 3: "navigate/direction/drive X to Y"
        match = re.search(r'(?:navigate|direction|route|drive|walk|bike)\s+(?:from\s+)?(.+?)\s+to\s+(.+?)(?:\s+by|\s+via|$)', query, re.IGNORECASE)
        if match:
            start = match.group(1).strip()
            end = match.group(2).strip()
            return (start, end)

        # Pattern 4: "between X and Y"
        match = re.search(r'between\s+(.+?)\s+and\s+(.+?)(?:\s+by|\s+via|$)', query, re.IGNORECASE)
        if match:
            start = match.group(1).strip()
            end = match.group(2).strip()
            return (start, end)

        # Pattern 5: "provide the route from X to Y"
        match = re.search(r'provide\s+(?:the\s+)?route\s+from\s+(.+?)\s+to\s+(.+?)$', query, re.IGNORECASE)
        if match:
            start = match.group(1).strip()
            end = match.group(2).strip()
            return (start, end)

        # Default: try to find two quoted strings or capitalized places
        quoted = re.findall(r'["\']([^"\']+)["\']', query)
        if len(quoted) >= 2:
            return (quoted[0], quoted[1])

        # Last resort: empty
        return (None, None)

    def handle_maps_query(self, query: str) -> List[Dict]:
        """
        Extract location/place and search Google Maps

        Args:
            query: User query about places/locations

        Returns:
            List[Dict]: Maps/place results
        """
        # Extract search parameters
        location = self._extract_location_filter(query)

        # Search for places
        return self.maps.search_places(query, location=location)

    def _extract_location_filter(self, query: str) -> str:
        """Extract location filter from query (e.g., 'in New York', 'near me')"""
        import re

        query_lower = query.lower()

        # Pattern 1: "in [location]"
        match = re.search(r'in\s+([a-zA-Z\s,]+?)(?:\s|$)', query_lower, re.IGNORECASE)
        if match:
            return match.group(1).strip()

        # Pattern 2: "near [location]"
        match = re.search(r'near\s+([a-zA-Z\s,]+?)(?:\s|$)', query_lower, re.IGNORECASE)
        if match:
            return match.group(1).strip()

        # Pattern 3: "[location]" at the end
        match = re.search(r',\s*([a-zA-Z\s]+)$', query)
        if match:
            return match.group(1).strip()

        return None

    def handle_web_search(self, query: str, max_results: int = 5) -> List[Dict]:
        """
        Perform web search for general queries

        Args:
            query: Search query
            max_results: Number of results to return

        Returns:
            List[Dict]: Web search results
        """
        return self.web_search.search(query, max_results=max_results)
