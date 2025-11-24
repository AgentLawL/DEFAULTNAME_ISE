"""
Transportation API - Flight/Train information and Navigation
Note: Real APIs like FlightAware require paid subscriptions
This uses mock data for demonstration
Navigation powered by OpenRouteService API
"""
from typing import Dict, List, Optional
from ... import config
from .api_client import APIClient
import requests

class TransportationAPI(APIClient):
    """Transportation API client (mock implementation)"""

    def __init__(self):
        super().__init__()
        self.api_key = config.TRANSPORTATION_API_KEY
        self.openroute_key = config.OPENROUTESERVICE_API_KEY
        print("ℹ️  Transportation API using mock data (FlightAware requires paid subscription)")
        self.use_mock = True

    def get_flight_info(self, origin: str, destination: str) -> List[Dict]:
        """
        Get flight information between two airports

        Args:
            origin: Origin airport code (e.g., "SFO")
            destination: Destination airport code (e.g., "LAX")

        Returns:
            List[Dict]: Flight information
        """
        return self._get_mock_flights(origin, destination)

    def get_train_schedule(self, route: str) -> List[Dict]:
        """
        Get train schedule for a route

        Args:
            route: Route description (e.g., "Boston to NYC")

        Returns:
            List[Dict]: Train schedule
        """
        return self._get_mock_trains(route)

    def _get_mock_flights(self, origin: str, destination: str) -> List[Dict]:
        """Mock flight data"""
        flights = [
            {
                "type": "flight",
                "airline": "United Airlines",
                "flight_number": "UA1234",
                "origin": origin.upper(),
                "destination": destination.upper(),
                "departure_time": "10:30 AM",
                "arrival_time": "12:45 PM",
                "status": "On Time",
                "duration": "2h 15m",
                "aircraft": "Boeing 737"
            },
            {
                "type": "flight",
                "airline": "Delta",
                "flight_number": "DL5678",
                "origin": origin.upper(),
                "destination": destination.upper(),
                "departure_time": "2:15 PM",
                "arrival_time": "4:30 PM",
                "status": "Delayed 15 min",
                "duration": "2h 15m",
                "aircraft": "Airbus A320"
            },
            {
                "type": "flight",
                "airline": "Southwest",
                "flight_number": "WN9012",
                "origin": origin.upper(),
                "destination": destination.upper(),
                "departure_time": "6:00 PM",
                "arrival_time": "8:20 PM",
                "status": "On Time",
                "duration": "2h 20m",
                "aircraft": "Boeing 737 MAX"
            }
        ]

        for flight in flights:
            flight["source"] = "mock_data"
            flight["route"] = f"{origin.upper()} → {destination.upper()}"

        return flights

    def _get_mock_trains(self, route: str) -> List[Dict]:
        """Mock train schedule"""
        trains = [
            {
                "type": "train",
                "operator": "Amtrak Northeast Regional",
                "train_number": "NR171",
                "route": route,
                "departure_time": "8:00 AM",
                "arrival_time": "12:30 PM",
                "duration": "4h 30m",
                "status": "On Time",
                "stops": ["Providence", "New Haven", "Stamford"]
            },
            {
                "type": "train",
                "operator": "Amtrak Acela Express",
                "train_number": "AC2150",
                "route": route,
                "departure_time": "11:00 AM",
                "arrival_time": "3:00 PM",
                "duration": "4h 0m",
                "status": "On Time",
                "stops": ["Providence", "New Haven"]
            },
            {
                "type": "train",
                "operator": "Amtrak Northeast Regional",
                "train_number": "NR195",
                "route": route,
                "departure_time": "3:30 PM",
                "arrival_time": "8:00 PM",
                "duration": "4h 30m",
                "status": "On Time",
                "stops": ["Providence", "New Haven", "Stamford", "New Rochelle"]
            }
        ]

        for train in trains:
            train["source"] = "mock_data"

        return trains

    def get_navigation(self, start_location: str, end_location: str, mode: str = "driving-car") -> Dict:
        """
        Get navigation/routing information between two locations

        Uses OpenRouteService API to calculate:
        - Distance
        - Travel time
        - Turn-by-turn directions
        - Route geometry

        Args:
            start_location: Starting location (address or place name)
            end_location: Destination location (address or place name)
            mode: Transportation mode - Options:
                  - "driving-car" (default)
                  - "driving-hgv" (heavy goods vehicle)
                  - "cycling-regular"
                  - "cycling-road"
                  - "cycling-mountain"
                  - "foot-walking"
                  - "foot-hiking"
                  - "wheelchair"

        Returns:
            Dict: Navigation information with distance, time, and directions
        """
        try:
            # Check if API key is configured
            if not self.openroute_key or self.openroute_key == "YOUR_OPENROUTESERVICE_KEY":
                print(f"⚠️  OpenRouteService API key not configured")
                return self._get_mock_navigation(start_location, end_location, mode)

            print(f"🗺️  Getting navigation from {start_location} to {end_location} (mode: {mode})")

            # Step 1: Geocode locations to get coordinates
            start_coords = self._geocode_location(start_location)
            end_coords = self._geocode_location(end_location)

            if not start_coords or not end_coords:
                print(f"❌ Could not geocode locations")
                return self._get_mock_navigation(start_location, end_location, mode)

            print(f"  📍 Start: {start_coords}")
            print(f"  📍 End: {end_coords}")

            # Step 2: Get route directions
            directions_url = f"{config.OPENROUTESERVICE_API_URL}/directions/{mode}"

            headers = {
                "Authorization": self.openroute_key,
                "Content-Type": "application/json"
            }

            body = {
                "coordinates": [start_coords, end_coords],
                "instructions": True,
                "units": "km"
            }

            response = requests.post(directions_url, json=body, headers=headers, timeout=10)
            response.raise_for_status()
            data = response.json()

            if "routes" not in data or len(data["routes"]) == 0:
                print(f"❌ No routes found")
                return self._get_mock_navigation(start_location, end_location, mode)

            route = data["routes"][0]
            summary = route["summary"]

            # Extract turn-by-turn directions
            steps = []
            if "segments" in route:
                for segment in route["segments"]:
                    for step in segment.get("steps", []):
                        instruction = step.get("instruction", "")
                        distance = step.get("distance", 0)
                        duration = step.get("duration", 0)

                        steps.append({
                            "instruction": instruction,
                            "distance_meters": round(distance, 1),
                            "distance_km": round(distance / 1000, 2),
                            "duration_seconds": round(duration, 1),
                            "duration_minutes": round(duration / 60, 1)
                        })

            # Format result
            result = {
                "type": "navigation",
                "start_location": start_location,
                "end_location": end_location,
                "mode": mode,
                "distance_km": round(summary["distance"], 2),
                "distance_miles": round(summary["distance"] * 0.621371, 2),
                "duration_seconds": round(summary["duration"], 1),
                "duration_minutes": round(summary["duration"] / 60, 1),
                "duration_hours": round(summary["duration"] / 3600, 2),
                "directions": steps[:15],  # Limit to first 15 steps
                "total_steps": len(steps),
                "source": "openrouteservice"
            }

            print(f"✅ Found route: {result['distance_km']} km, {result['duration_minutes']} minutes")

            return result

        except requests.exceptions.RequestException as e:
            print(f"❌ OpenRouteService error: {str(e)}")
            return self._get_mock_navigation(start_location, end_location, mode)
        except Exception as e:
            print(f"❌ Unexpected navigation error: {str(e)}")
            return self._get_mock_navigation(start_location, end_location, mode)

    def _geocode_location(self, location: str) -> Optional[List[float]]:
        """
        Convert location name/address to coordinates [longitude, latitude]

        Args:
            location: Location name or address

        Returns:
            List[float]: [longitude, latitude] or None if geocoding fails
        """
        try:
            geocode_url = f"{config.OPENROUTESERVICE_API_URL}/geocode/search"

            headers = {
                "Authorization": self.openroute_key
            }

            params = {
                "text": location,
                "size": 1  # Only get top result
            }

            response = requests.get(geocode_url, headers=headers, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()

            if "features" in data and len(data["features"]) > 0:
                coords = data["features"][0]["geometry"]["coordinates"]
                return coords  # [longitude, latitude]

            return None

        except Exception as e:
            print(f"❌ Geocoding error for '{location}': {str(e)}")
            return None

    def _get_mock_navigation(self, start_location: str, end_location: str, mode: str) -> Dict:
        """
        Mock navigation data for demonstration

        Args:
            start_location: Starting location
            end_location: Destination location
            mode: Transportation mode

        Returns:
            Dict: Mock navigation information
        """
        # Estimate based on mode
        mode_speeds = {
            "driving-car": 60,  # km/h
            "cycling-regular": 15,
            "foot-walking": 5
        }

        speed = mode_speeds.get(mode, 50)
        distance_km = 25.5  # Mock distance
        duration_hours = distance_km / speed
        duration_minutes = duration_hours * 60

        mock_directions = [
            {"instruction": f"Start at {start_location}", "distance_km": 0, "duration_minutes": 0},
            {"instruction": "Turn right onto Main Street", "distance_km": 1.2, "duration_minutes": 1.2},
            {"instruction": "Continue straight for 5 km", "distance_km": 5.0, "duration_minutes": 5.0},
            {"instruction": "Turn left onto Highway 101", "distance_km": 15.3, "duration_minutes": 15.3},
            {"instruction": "Take exit 42 toward downtown", "distance_km": 3.5, "duration_minutes": 3.5},
            {"instruction": f"Arrive at {end_location}", "distance_km": 0.5, "duration_minutes": 0.5}
        ]

        return {
            "type": "navigation",
            "start_location": start_location,
            "end_location": end_location,
            "mode": mode,
            "distance_km": distance_km,
            "distance_miles": round(distance_km * 0.621371, 2),
            "duration_minutes": round(duration_minutes, 1),
            "duration_hours": round(duration_hours, 2),
            "directions": mock_directions,
            "total_steps": len(mock_directions),
            "source": "mock_data",
            "note": "This is mock data. Configure OPENROUTESERVICE_API_KEY in .env for real navigation."
        }
