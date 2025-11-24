"""
Web Search - DuckDuckGo, SerpAPI, and Google Custom Search integration
"""
import requests
from bs4 import BeautifulSoup
from typing import List, Dict, Optional
from ... import config
from .api_client import APIClient
import os
import base64

class WebSearch(APIClient):
    """Web search using DuckDuckGo (free), SerpAPI (paid), or Google (image search)"""

    def __init__(self):
        super().__init__()
        self.engine = config.WEB_SEARCH_ENGINE
        self.serpapi_key = config.SERPAPI_KEY
        self.max_results = config.WEB_SEARCH_MAX_RESULTS

        if self.engine == "serpapi" and self.serpapi_key == "YOUR_SERPAPI_KEY":
            print("⚠️  SerpAPI key not configured - using DuckDuckGo")
            self.engine = "duckduckgo"

        print(f"ℹ️  Web search using: {self.engine}")

    def search(self, query: str, max_results: int = None) -> List[Dict]:
        """
        Search the web

        Args:
            query: Search query
            max_results: Number of results (default: config.WEB_SEARCH_MAX_RESULTS)

        Returns:
            List[Dict]: Search results with title, snippet, url
        """
        max_results = max_results or self.max_results

        if self.engine == "serpapi":
            return self._search_serpapi(query, max_results)
        else:
            return self._search_duckduckgo(query, max_results)

    def _search_duckduckgo(self, query: str, max_results: int) -> List[Dict]:
        """
        Search using DuckDuckGo HTML scraping (free, no API key)

        Note: This is a basic implementation. For production, consider:
        - duckduckgo-search library (pip install duckduckgo-search)
        - Rate limiting to avoid being blocked
        """
        try:
            # DuckDuckGo HTML search
            url = "https://html.duckduckgo.com/html/"
            params = {"q": query}
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }

            response = requests.post(url, data=params, headers=headers, timeout=10)
            response.raise_for_status()

            # Parse HTML
            soup = BeautifulSoup(response.text, 'html.parser')
            results = []

            # Find result divs
            result_divs = soup.find_all('div', class_='result', limit=max_results)

            for div in result_divs:
                # Extract title
                title_tag = div.find('a', class_='result__a')
                title = title_tag.get_text(strip=True) if title_tag else "No title"
                url = title_tag.get('href', '') if title_tag else ''

                # Extract snippet
                snippet_tag = div.find('a', class_='result__snippet')
                snippet = snippet_tag.get_text(strip=True) if snippet_tag else "No description"

                results.append({
                    "type": "web_result",
                    "title": title,
                    "snippet": snippet,
                    "url": url,
                    "source": "duckduckgo"
                })

            return results[:max_results]

        except Exception as e:
            print(f"DuckDuckGo search error: {str(e)}")
            raise Exception(f"Web search failed: {str(e)}")

    def _search_serpapi(self, query: str, max_results: int) -> List[Dict]:
        """
        Search using SerpAPI (paid, requires API key)
        Free tier: 100 searches/month
        """
        try:
            url = "https://serpapi.com/search"
            params = {
                "q": query,
                "api_key": self.serpapi_key,
                "num": max_results
            }

            data = self._make_request(url, params=params)

            results = []
            for item in data.get("organic_results", [])[:max_results]:
                results.append({
                    "type": "web_result",
                    "title": item.get("title", "No title"),
                    "snippet": item.get("snippet", "No description"),
                    "url": item.get("link", ""),
                    "source": "serpapi"
                })

            return results

        except Exception as e:
            print(f"SerpAPI search error: {str(e)}")
            raise Exception(f"Web search failed: {str(e)}")

    def search_image_google(self, image_path: str, max_results: int = 10) -> List[Dict]:
        """
        Search for similar images using Google Lens via SerpAPI

        Workflow:
        1. Upload image to imgbb (temporary hosting)
        2. Use Google Lens API via SerpAPI with the image URL

        Args:
            image_path: Path to local image file
            max_results: Number of results to return

        Returns:
            List[Dict]: Search results with title, snippet, url
        """
        try:
            # Check if API keys are configured
            if not self.serpapi_key or self.serpapi_key == "YOUR_SERPAPI_KEY":
                print(f"⚠️  SerpAPI key not configured - skipping image search")
                print(f"ℹ️  Set SERPAPI_KEY in .env file to enable Google Lens search")
                return []

            if not config.IMGBB_API_KEY or config.IMGBB_API_KEY == "your_imgbb_api_key_here":
                print(f"⚠️  imgbb API key not configured - skipping image search")
                print(f"ℹ️  Set IMGBB_API_KEY in .env file to enable image search")
                return []

            print(f"🔍 Uploading image to imgbb for temporary hosting...")

            # Step 1: Upload image to imgbb
            with open(image_path, 'rb') as image_file:
                image_data = base64.b64encode(image_file.read()).decode('utf-8')

            imgbb_url = "https://api.imgbb.com/1/upload"
            imgbb_payload = {
                "key": config.IMGBB_API_KEY,
                "image": image_data
            }

            imgbb_response = requests.post(imgbb_url, data=imgbb_payload, timeout=10)
            imgbb_response.raise_for_status()
            imgbb_data = imgbb_response.json()

            if not imgbb_data.get("success"):
                print(f"❌ imgbb upload failed: {imgbb_data.get('error', {}).get('message', 'Unknown error')}")
                return []

            image_url = imgbb_data["data"]["url"]
            print(f"  ✓ Image uploaded: {image_url}")

            # Step 2: Use Google Lens via SerpAPI
            print(f"🔍 Searching with Google Lens via SerpAPI...")

            serpapi_url = "https://serpapi.com/search"
            search_params = {
                "engine": "google_lens",
                "url": image_url,
                "api_key": self.serpapi_key,
                "hl": "en"  # Language
            }

            search_response = requests.get(serpapi_url, params=search_params, timeout=30)
            search_response.raise_for_status()
            search_data = search_response.json()

            # Debug: Print the response structure
            print(f"📊 Google Lens API Response Keys: {list(search_data.keys())}")

            results = []

            # Extract visual matches (similar images/products)
            visual_matches = search_data.get("visual_matches", [])
            print(f"  Found {len(visual_matches)} visual matches")
            for item in visual_matches[:max_results]:
                result_item = {
                    "type": "visual_match",
                    "title": item.get("title", "No title"),
                    "snippet": item.get("source", "No description"),
                    "url": item.get("link", ""),
                    "image_url": item.get("thumbnail", ""),
                    "source": "google_lens"
                }
                # Add price info if available
                if "price" in item:
                    result_item["price"] = item.get("price", {}).get("value", "")
                results.append(result_item)

            # Extract related content
            related_content = search_data.get("related_content", [])
            print(f"  Found {len(related_content)} related content items")
            for item in related_content[:3]:  # Limit related content
                results.append({
                    "type": "related_content",
                    "title": item.get("query", "No title"),
                    "snippet": "Related search",
                    "url": item.get("link", ""),
                    "image_url": item.get("thumbnail", ""),
                    "source": "google_lens"
                })

            print(f"✅ Found {len(results)} results from Google Lens")

            return results

        except requests.exceptions.RequestException as e:
            print(f"❌ Image search error: {str(e)}")
            return []
        except Exception as e:
            print(f"❌ Unexpected error during image search: {str(e)}")
            return []

    def search_images(self, query: str, max_results: int = 10) -> List[Dict]:
        """
        Search for images based on text query using SerpAPI

        Similar to Perplexica's image search - uses search engines to find images

        Args:
            query: Text search query for images
            max_results: Number of images to return (default: 10)

        Returns:
            List of image results with:
            - img_src: Direct image URL
            - url: Source page URL
            - title: Image title/description
        """
        try:
            if not self.serpapi_key or self.serpapi_key == "YOUR_SERPAPI_KEY":
                print(f"⚠️  SerpAPI key not configured - cannot search images")
                return []

            print(f"🖼️  Searching images for: {query}")

            # Use SerpAPI Google Images search
            params = {
                "engine": "google_images",
                "q": query,
                "api_key": self.serpapi_key,
                "num": max_results,
                "ijn": "0"
            }

            response = requests.get(
                "https://serpapi.com/search",
                params=params,
                timeout=10
            )
            response.raise_for_status()
            data = response.json()

            # Extract image results
            images = []
            if "images_results" in data:
                for item in data["images_results"][:max_results]:
                    images.append({
                        "img_src": item.get("original", item.get("thumbnail", "")),
                        "url": item.get("link", item.get("source", "")),
                        "title": item.get("title", "Image result")
                    })

            print(f"✅ Found {len(images)} image results")
            return images

        except Exception as e:
            print(f"❌ Image search failed: {str(e)}")
            return []
