"""
Maps API - Google Maps integration via SerpAPI
Provides place search and details using Google Maps API
"""
from typing import Dict, List, Optional
from ... import config
from .api_client import APIClient

class MapsAPI(APIClient):
    """Google Maps API client via SerpAPI"""

    def __init__(self):
        super().__init__()
        self.api_key = config.SERPAPI_KEY
        self.base_url = "https://serpapi.com/search"

        if not self.api_key or self.api_key == "YOUR_SERPAPI_KEY":
            print("⚠️  SerpAPI key not configured - Maps functionality unavailable")
            self.use_mock = True
        else:
            self.use_mock = False
            print("✅ Maps API initialized with SerpAPI")

    def search_places(self, query: str, location: Optional[str] = None, type: Optional[str] = None) -> List[Dict]:
        """
        Search for places using Google Maps

        Args:
            query: Search query (e.g., "coffee shops", "restaurants near me", "Starbucks")
            location: Optional location filter (e.g., "New York, NY")
            type: Optional place type (e.g., "restaurant", "cafe", "store")

        Returns:
            List[Dict]: Place search results with name, address, rating, etc.
        """
        if self.use_mock:
            return self._get_mock_places(query)

        try:
            # Build search query
            search_query = query
            if location:
                search_query = f"{query} in {location}"

            params = {
                "engine": "google_maps",
                "q": search_query,
                "type": "search",
                "api_key": self.api_key
            }

            print(f"🗺️  Searching Google Maps: {search_query}")
            data = self._make_request(self.base_url, params=params)

            # Extract local results
            local_results = data.get("local_results", [])

            if not local_results:
                print(f"⚠️  No places found for: {search_query}")
                return [{
                    "type": "maps_search",
                    "query": query,
                    "message": f"No places found for '{search_query}'",
                    "results_count": 0
                }]

            # Format results
            places = []
            for idx, place in enumerate(local_results[:10]):  # Limit to top 10
                place_data = {
                    "type": "maps_place",
                    "rank": idx + 1,
                    "title": place.get("title", "Unknown"),
                    "address": place.get("address", "N/A"),
                    "rating": place.get("rating", None),
                    "reviews": place.get("reviews", 0),
                    "type": place.get("type", ""),
                    "phone": place.get("phone", "N/A"),
                    "website": place.get("website", "N/A"),
                    "place_id": place.get("place_id", ""),
                    "gps_coordinates": place.get("gps_coordinates", {}),
                    "source": "google_maps"
                }

                # Extract additional info
                if "hours" in place:
                    place_data["hours"] = place["hours"]
                if "price" in place:
                    place_data["price_level"] = place["price"]
                if "service_options" in place:
                    place_data["service_options"] = place["service_options"]

                places.append(place_data)

            print(f"✅ Found {len(places)} places")
            return places

        except Exception as e:
            print(f"❌ Maps search error: {str(e)}")
            return [{
                "type": "maps_search",
                "error": str(e),
                "query": query,
                "message": "Failed to search places. Using mock data.",
                **self._get_mock_places(query)[0]
            }]

    def get_place_details(self, place_id: str) -> Dict:
        """
        Get detailed information about a specific place

        Args:
            place_id: Google Maps place_id

        Returns:
            Dict: Detailed place information including reviews, photos, hours
        """
        if self.use_mock:
            return self._get_mock_place_details(place_id)

        try:
            params = {
                "engine": "google_maps",
                "type": "place",
                "place_id": place_id,
                "api_key": self.api_key
            }

            print(f"🗺️  Getting place details: {place_id}")
            data = self._make_request(self.base_url, params=params)

            # Extract place details
            place_info = data.get("place_info", {})
            reviews = data.get("reviews", [])

            details = {
                "type": "maps_place_details",
                "place_id": place_id,
                "title": place_info.get("title", "Unknown"),
                "address": place_info.get("address", "N/A"),
                "rating": place_info.get("rating", None),
                "reviews_count": place_info.get("reviews", 0),
                "phone": place_info.get("phone", "N/A"),
                "website": place_info.get("website", "N/A"),
                "hours": place_info.get("hours", []),
                "service_options": place_info.get("service_options", {}),
                "price_level": place_info.get("price", "N/A"),
                "gps_coordinates": place_info.get("gps_coordinates", {}),
                "reviews": reviews[:5],  # Top 5 reviews
                "source": "google_maps"
            }

            print(f"✅ Retrieved details for: {details['title']}")
            return details

        except Exception as e:
            print(f"❌ Place details error: {str(e)}")
            return {
                "type": "maps_place_details",
                "error": str(e),
                "place_id": place_id,
                "message": "Failed to get place details"
            }

    def _get_mock_places(self, query: str) -> List[Dict]:
        """Mock place search data for testing"""
        query_lower = query.lower()

        # Determine mock data based on query
        if "coffee" in query_lower or "cafe" in query_lower or "starbucks" in query_lower:
            places = [
                {
                    "type": "maps_place",
                    "rank": 1,
                    "title": "Starbucks Coffee",
                    "address": "123 Main St, New York, NY 10001",
                    "rating": 4.2,
                    "reviews": 1250,
                    "type": "Coffee shop",
                    "phone": "(212) 555-0123",
                    "website": "https://starbucks.com",
                    "place_id": "mock_place_1",
                    "hours": "Open 6:00 AM - 9:00 PM",
                    "price_level": "$$",
                    "service_options": {"Dine-in": True, "Takeout": True, "Delivery": True},
                    "source": "mock_data"
                },
                {
                    "type": "maps_place",
                    "rank": 2,
                    "title": "Blue Bottle Coffee",
                    "address": "456 Broadway, New York, NY 10012",
                    "rating": 4.5,
                    "reviews": 890,
                    "type": "Coffee shop",
                    "phone": "(212) 555-0456",
                    "website": "https://bluebottlecoffee.com",
                    "place_id": "mock_place_2",
                    "hours": "Open 7:00 AM - 7:00 PM",
                    "price_level": "$$$",
                    "service_options": {"Dine-in": True, "Takeout": True},
                    "source": "mock_data"
                }
            ]
        elif "restaurant" in query_lower or "food" in query_lower:
            places = [
                {
                    "type": "maps_place",
                    "rank": 1,
                    "title": "The Italian Kitchen",
                    "address": "789 5th Ave, New York, NY 10022",
                    "rating": 4.6,
                    "reviews": 2340,
                    "type": "Italian restaurant",
                    "phone": "(212) 555-0789",
                    "website": "https://italiankitchen.com",
                    "place_id": "mock_place_3",
                    "hours": "Open 11:00 AM - 11:00 PM",
                    "price_level": "$$$",
                    "service_options": {"Dine-in": True, "Takeout": True, "Delivery": True, "Reservations": True},
                    "source": "mock_data"
                }
            ]
        else:
            # Generic results
            places = [
                {
                    "type": "maps_place",
                    "rank": 1,
                    "title": f"Place for '{query}'",
                    "address": "123 Generic St, City, State 00000",
                    "rating": 4.0,
                    "reviews": 500,
                    "type": "Business",
                    "phone": "(555) 555-5555",
                    "website": "N/A",
                    "place_id": "mock_generic",
                    "hours": "Open 9:00 AM - 6:00 PM",
                    "source": "mock_data"
                }
            ]

        return places

    def _get_mock_place_details(self, place_id: str) -> Dict:
        """Mock place details for testing"""
        return {
            "type": "maps_place_details",
            "place_id": place_id,
            "title": "Mock Place",
            "address": "123 Mock Street, Mock City, MC 12345",
            "rating": 4.3,
            "reviews_count": 1500,
            "phone": "(555) 555-1234",
            "website": "https://mockplace.com",
            "hours": [
                "Monday: 9:00 AM - 6:00 PM",
                "Tuesday: 9:00 AM - 6:00 PM",
                "Wednesday: 9:00 AM - 6:00 PM",
                "Thursday: 9:00 AM - 6:00 PM",
                "Friday: 9:00 AM - 8:00 PM",
                "Saturday: 10:00 AM - 8:00 PM",
                "Sunday: 10:00 AM - 6:00 PM"
            ],
            "service_options": {
                "Dine-in": True,
                "Takeout": True,
                "Delivery": True,
                "Curbside pickup": True
            },
            "price_level": "$$",
            "reviews": [
                {"rating": 5, "text": "Great place! Highly recommend.", "author": "John D."},
                {"rating": 4, "text": "Good service and atmosphere.", "author": "Sarah M."},
                {"rating": 5, "text": "Best in town!", "author": "Mike R."}
            ],
            "source": "mock_data"
        }
