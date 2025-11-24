"""
External API Client - Base class with error handling and caching
"""
import requests
from typing import Dict, Any, Optional
from cachetools import TTLCache
from ... import config

class APIClient:
    """Base API client with caching and error handling"""

    def __init__(self, cache_ttl: int = None):
        self.cache_ttl = cache_ttl or config.CACHE_TTL
        self.cache = TTLCache(maxsize=100, ttl=self.cache_ttl)

    def _make_request(
        self,
        url: str,
        params: Optional[Dict] = None,
        headers: Optional[Dict] = None,
        method: str = "GET",
        timeout: int = 10
    ) -> Dict[str, Any]:
        """
        Make HTTP request with error handling

        Args:
            url: API endpoint
            params: Query parameters
            headers: HTTP headers
            method: HTTP method (GET/POST)
            timeout: Request timeout in seconds

        Returns:
            Dict: JSON response

        Raises:
            Exception: On API error
        """
        # Generate cache key
        cache_key = f"{method}:{url}:{str(params)}"

        # Check cache
        if cache_key in self.cache:
            return self.cache[cache_key]

        try:
            if method == "GET":
                response = requests.get(
                    url,
                    params=params,
                    headers=headers,
                    timeout=timeout
                )
            else:
                response = requests.post(
                    url,
                    json=params,
                    headers=headers,
                    timeout=timeout
                )

            response.raise_for_status()
            result = response.json()

            # Cache successful response
            self.cache[cache_key] = result

            return result

        except requests.exceptions.Timeout:
            raise Exception(f"API request timeout: {url}")
        except requests.exceptions.RequestException as e:
            raise Exception(f"API request failed: {str(e)}")
        except ValueError:
            raise Exception(f"Invalid JSON response from API: {url}")

    def clear_cache(self):
        """Clear all cached responses"""
        self.cache.clear()
