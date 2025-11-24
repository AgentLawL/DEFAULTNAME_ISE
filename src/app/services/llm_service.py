"""
LLM Service - DeepSeek API wrapper
"""
import requests
import urllib3
import os
import hashlib
import json
from typing import Optional, Dict, Any, List
from cachetools import TTLCache
from ... import config

# Suppress SSL warnings for development
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class LLMService:
    """Wrapper for LLM API calls with fallback support and caching"""

    def __init__(self):
        # Primary LLM (DeepSeek)
        self.primary_api_url = config.DEEPSEEK_API_URL
        self.primary_api_key = config.DEEPSEEK_API_KEY
        self.primary_model = config.DEEPSEEK_MODEL

        # Fallback LLM (Claude)
        self.fallback_api_url = config.CLAUDE_API_URL
        self.fallback_api_key = config.CLAUDE_API_KEY
        self.fallback_model = config.CLAUDE_MODEL

        # For backward compatibility
        self.api_url = self.primary_api_url
        self.api_key = self.primary_api_key
        self.model = self.primary_model

        self.use_claude_for_uploads = True  # Flag to use Claude for file processing

        # Initialize LLM response cache
        self.cache_ttl = getattr(config, 'LLM_CACHE_TTL', 7200)  # Default 2 hours
        self.cache_maxsize = getattr(config, 'LLM_CACHE_MAXSIZE', 500)
        self.llm_cache = TTLCache(maxsize=self.cache_maxsize, ttl=self.cache_ttl)
        print(f"✅ LLM Service initialized with cache (TTL: {self.cache_ttl}s, MaxSize: {self.cache_maxsize})")

    def _generate_cache_key(
        self,
        prompt: str,
        temperature: float,
        max_tokens: Optional[int],
        use_fallback: bool,
        model: Optional[str] = None
    ) -> str:
        """
        Generate cache key for LLM request
        
        Args:
            prompt: User prompt
            temperature: Temperature setting
            max_tokens: Max tokens setting
            use_fallback: Whether using fallback model
            model: Model name (optional, for explicit model selection)
        
        Returns:
            str: Cache key (hash of parameters)
        """
        # Create a normalized cache key from all parameters
        cache_data = {
            "prompt": prompt.strip(),
            "temperature": round(temperature, 2),  # Round to avoid float precision issues
            "max_tokens": max_tokens,
            "use_fallback": use_fallback,
            "model": model or (self.fallback_model if use_fallback else self.primary_model)
        }
        
        # Generate hash from JSON string
        cache_str = json.dumps(cache_data, sort_keys=True)
        cache_key = hashlib.sha256(cache_str.encode('utf-8')).hexdigest()
        return f"llm:{cache_key}"

    def clear_cache(self):
        """Clear all cached LLM responses"""
        self.llm_cache.clear()
        print("🗑️  LLM cache cleared")

    def _call_claude(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 1000,
        retry_count: int = 0,
        max_retries: int = 3
    ) -> str:
        """
        Call Claude API with retry logic and improved error handling

        Args:
            prompt: User prompt
            temperature: Temperature setting
            max_tokens: Max tokens to generate
            retry_count: Current retry attempt (internal use)
            max_retries: Maximum number of retries for transient failures

        Returns:
            str: Claude API response
        """
        headers = {
            "x-api-key": self.fallback_api_key,
            "anthropic-version": "2023-06-01",  # Anthropic API version
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.fallback_model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": [
                {"role": "user", "content": prompt}
            ]
        }

        proxies = None
        http_proxy = os.getenv('HTTP_PROXY') or os.getenv('http_proxy')
        https_proxy = os.getenv('HTTPS_PROXY') or os.getenv('https_proxy')

        if http_proxy or https_proxy:
            proxies = {
                'http': http_proxy,
                'https': https_proxy
            }

        try:
            response = requests.post(
                self.fallback_api_url,
                json=payload,
                headers=headers,
                timeout=60,
                proxies=proxies
            )
            response.raise_for_status()

            result = response.json()

            # Validate response structure before parsing
            if not isinstance(result, dict):
                raise ValueError(f"Invalid response type: expected dict, got {type(result)}")

            if "content" not in result:
                raise ValueError(f"Missing 'content' field in response. Keys: {list(result.keys())}")

            if not isinstance(result["content"], list) or len(result["content"]) == 0:
                raise ValueError(f"Invalid 'content' field: expected non-empty list, got {result.get('content')}")

            if "text" not in result["content"][0]:
                raise ValueError(f"Missing 'text' field in content[0]. Keys: {list(result['content'][0].keys())}")

            return result["content"][0]["text"].strip()

        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout) as e:
            # Retry transient network errors with exponential backoff
            if retry_count < max_retries:
                wait_time = 2 ** retry_count  # Exponential backoff: 1s, 2s, 4s
                print(f"⚠️  Claude API connection error (attempt {retry_count + 1}/{max_retries + 1}): {str(e)}")
                print(f"   Retrying in {wait_time}s...")
                import time
                time.sleep(wait_time)
                return self._call_claude(prompt, temperature, max_tokens, retry_count + 1, max_retries)
            else:
                print(f"❌ Claude API failed after {max_retries + 1} attempts: {str(e)}")
                raise

        except requests.exceptions.HTTPError as e:
            # Log detailed HTTP errors
            status_code = e.response.status_code if e.response else "unknown"
            error_body = ""
            try:
                if e.response:
                    error_body = e.response.json()
            except:
                try:
                    if e.response:
                        error_body = e.response.text
                except:
                    error_body = "Could not read response body"

            print(f"❌ Claude API HTTP {status_code} error: {str(e)}")
            if error_body:
                print(f"   Response: {error_body}")
            raise

        except ValueError as e:
            # Log response parsing errors
            print(f"❌ Claude API response parsing error: {str(e)}")
            raise

        except Exception as e:
            # Log any other unexpected errors
            print(f"❌ Claude API unexpected error: {type(e).__name__}: {str(e)}")
            raise

    def _call_cerebras(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 1000
    ) -> str:
        """Call Cerebras API"""
        cerebras_api_key = config.CEREBRAS_API_KEY
        cerebras_api_url = config.CEREBRAS_API_URL
        cerebras_model = config.CEREBRAS_MODEL

        headers = {
            "Authorization": f"Bearer {cerebras_api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": cerebras_model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": temperature
        }

        if max_tokens:
            payload["max_tokens"] = max_tokens

        proxies = None
        http_proxy = os.getenv('HTTP_PROXY') or os.getenv('http_proxy')
        https_proxy = os.getenv('HTTPS_PROXY') or os.getenv('https_proxy')

        if http_proxy or https_proxy:
            proxies = {
                'http': http_proxy,
                'https': https_proxy
            }

        response = requests.post(
            cerebras_api_url,
            json=payload,
            headers=headers,
            timeout=60,
            proxies=proxies
        )
        response.raise_for_status()

        result = response.json()
        return result["choices"][0]["message"]["content"].strip()

    def chat(
        self,
        prompt: str,
        temperature: float = 0.0,
        max_tokens: Optional[int] = None,
        use_fallback: bool = False,
        model_provider: Optional[str] = None
    ) -> str:
        """
        Send chat completion request with model selection and automatic fallback

        Args:
            prompt: User prompt
            temperature: 0.0 for deterministic, higher for creative
            max_tokens: Max response tokens (None = no limit)
            use_fallback: Force use of Claude API (deprecated, use model_provider)
            model_provider: Model to use - "cerebras", "deepseek", or "claude"
                          If None, defaults to cerebras

        Returns:
            str: LLM response content
        """
        # Determine which model to use
        if model_provider is None:
            # Default to cerebras
            model_provider = "cerebras"

        # Backward compatibility: use_fallback maps to claude
        if use_fallback:
            model_provider = "claude"

        model_provider = model_provider.lower()

        # Generate cache key (include model in cache key)
        cache_key = self._generate_cache_key(prompt, temperature, max_tokens, use_fallback, model_provider)

        # Check cache first
        if cache_key in self.llm_cache:
            cached_response = self.llm_cache[cache_key]
            print(f"💾 LLM cache hit for prompt (model: {model_provider}, length: {len(prompt)} chars)")
            return cached_response

        # Cache miss - make API call
        print(f"🌐 LLM cache miss - making API call (model: {model_provider}, prompt length: {len(prompt)} chars)")

        # Define fallback order based on selected model
        if model_provider == "cerebras":
            model_order = ["cerebras", "deepseek", "claude"]
        elif model_provider == "deepseek":
            model_order = ["deepseek", "cerebras", "claude"]
        elif model_provider == "claude":
            model_order = ["claude", "deepseek", "cerebras"]
        else:
            # Unknown model, default to cerebras
            print(f"⚠️  Unknown model '{model_provider}', defaulting to cerebras")
            model_order = ["cerebras", "deepseek", "claude"]

        # Try models in order with automatic fallback
        last_error = None
        for model_name in model_order:
            try:
                print(f"🔄 Trying {model_name}...")

                if model_name == "cerebras":
                    if config.CEREBRAS_API_KEY and config.CEREBRAS_API_KEY != "YOUR_CEREBRAS_API_KEY_HERE":
                        response = self._call_cerebras(prompt, temperature, max_tokens or 1000)
                        print(f"✅ Cerebras API succeeded")
                        self.llm_cache[cache_key] = response
                        return response
                    else:
                        print(f"⚠️  Cerebras API key not configured, skipping...")
                        continue

                elif model_name == "deepseek":
                    if self.primary_api_key and self.primary_api_key != "YOUR_DEEPSEEK_API_KEY_HERE":
                        # Use existing DeepSeek code
                        headers = {
                            "Authorization": f"Bearer {self.primary_api_key}",
                            "Content-Type": "application/json"
                        }
                        payload = {
                            "model": self.primary_model,
                            "messages": [{"role": "user", "content": prompt}],
                            "temperature": temperature
                        }
                        if max_tokens:
                            payload["max_tokens"] = max_tokens

                        proxies = None
                        http_proxy = os.getenv('HTTP_PROXY') or os.getenv('http_proxy')
                        https_proxy = os.getenv('HTTPS_PROXY') or os.getenv('https_proxy')
                        if http_proxy or https_proxy:
                            proxies = {'http': http_proxy, 'https': https_proxy}

                        response_obj = requests.post(
                            self.primary_api_url,
                            json=payload,
                            headers=headers,
                            timeout=30,
                            verify=False,
                            proxies=proxies
                        )
                        response_obj.raise_for_status()
                        result = response_obj.json()
                        response = result["choices"][0]["message"]["content"].strip()
                        print(f"✅ DeepSeek API succeeded")
                        self.llm_cache[cache_key] = response
                        return response
                    else:
                        print(f"⚠️  DeepSeek API key not configured, skipping...")
                        continue

                elif model_name == "claude":
                    if self.fallback_api_key and self.fallback_api_key != "YOUR_CLAUDE_API_KEY_HERE":
                        response = self._call_claude(prompt, temperature, max_tokens or 1000)
                        print(f"✅ Claude API succeeded")
                        self.llm_cache[cache_key] = response
                        return response
                    else:
                        print(f"⚠️  Claude API key not configured, skipping...")
                        continue

            except Exception as e:
                print(f"❌ {model_name} failed: {str(e)}")
                last_error = e
                continue

        # All models failed
        error_msg = f"All LLM APIs failed. Last error: {str(last_error)}"
        print(f"❌ {error_msg}")
        raise Exception(error_msg)

    def classify(self, prompt: str, options: list) -> str:
        """
        Classification task - returns one of the provided options

        Args:
            prompt: Classification prompt
            options: List of valid options (e.g., ["yes", "no"])

        Returns:
            str: One of the options (lowercased)
        """
        full_prompt = f"{prompt}\nAnswer ONLY with one of: {', '.join(options)}"
        response = self.chat(full_prompt, temperature=0.0, max_tokens=10)

        # Extract first matching option
        response_lower = response.lower()
        for option in options:
            if option.lower() in response_lower:
                return option.lower()

        # Fallback to first option if no match
        return options[0].lower()

    def process_uploaded_file(
        self,
        filename: str,
        content: str,
        file_type: str,
        llm_model: str = "cerebras"
    ) -> str:
        """
        Process uploaded file content with specified LLM model

        Args:
            filename: Name of the uploaded file
            content: File content
            file_type: Type of file
            llm_model: LLM model to use (cerebras, deepseek, claude)

        Returns:
            str: Summary or analysis of the file
        """
        prompt = f"""Analyze the following uploaded file and provide a concise summary:

Filename: {filename}
File Type: {file_type}

Content:
{content[:2000]}  # Limit to first 2000 characters

Please provide:
1. A brief summary of the content
2. Key points or important information
3. The main purpose or topic of this file

Keep your response concise and informative."""

        try:
            # Use specified LLM model for file processing
            return self.chat(prompt, temperature=0.3, max_tokens=500, model_provider=llm_model)
        except Exception as e:
            return f"File uploaded successfully but analysis failed: {str(e)}"

    def generate_answer_from_sources(
        self,
        query: str,
        search_results: List[Dict[str, Any]],
        source_type: str
    ) -> str:
        """
        Generate a natural language answer based on search results

        Args:
            query: Original user query
            search_results: List of search results (RAG/API/Web)
            source_type: Type of source ("rag", "api", "web")

        Returns:
            Generated answer text
        """
        # Format search results as context
        context = self._format_context(search_results, source_type)

        # Build prompt
        prompt = self._build_answer_prompt(query, context)

        # Call LLM
        try:
            answer = self.chat(prompt, temperature=0.7, max_tokens=1000)
            return answer
        except Exception as e:
            print(f"LLM generation error: {e}")
            return f"I found {len(search_results)} results for your query, but encountered an error generating the answer. Please check the sources below."

    def _format_context(self, results: List[Dict[str, Any]], source_type: str) -> str:
        """Format search results into context for LLM"""
        if source_type == "rag":
            # Format RAG results
            context_parts = []
            for i, result in enumerate(results, 1):
                text = result.get('text', '')
                source = result.get('source_file', 'Unknown')
                context_parts.append(f"[{i}] From {source}:\n{text[:500]}")  # Limit length
            return "\n\n".join(context_parts)

        elif source_type == "api":
            # Format API results (weather, finance, etc.)
            context_parts = []
            for i, result in enumerate(results, 1):
                if 'temperature' in result:
                    # Weather result
                    context_parts.append(
                        f"[{i}] Weather in {result.get('city', 'Unknown')}:\n"
                        f"Temperature: {result.get('temperature')}°C\n"
                        f"Conditions: {result.get('description', 'N/A')}\n"
                        f"Humidity: {result.get('humidity', 'N/A')}%"
                    )
                elif 'price' in result:
                    # Finance result
                    context_parts.append(
                        f"[{i}] Stock {result.get('symbol', 'Unknown')}:\n"
                        f"Price: ${result.get('price')}\n"
                        f"Change: {result.get('change')}\n"
                        f"Volume: {result.get('volume', 'N/A')}"
                    )
                else:
                    # Generic API result
                    context_parts.append(f"[{i}] {result}")
            return "\n\n".join(context_parts)

        elif source_type == "web":
            # Format web search results
            context_parts = []
            for i, result in enumerate(results, 1):
                title = result.get('title', 'No title')
                snippet = result.get('snippet', '')
                url = result.get('url', '')
                context_parts.append(
                    f"[{i}] {title}\n"
                    f"URL: {url}\n"
                    f"Content: {snippet}"
                )
            return "\n\n".join(context_parts)

        return str(results)

    def _build_answer_prompt(self, query: str, context: str) -> str:
        """Build the prompt for answer generation"""
        return f"""You are a helpful AI assistant. Answer the user's question based on the provided search results.

Question: {query}

Search Results:
{context}

Instructions:
1. Provide a clear, comprehensive answer to the question
2. Synthesize information from multiple sources when relevant
3. Reference sources using [1], [2], etc. when making specific claims
4. If the search results don't fully answer the question, acknowledge what information is available
5. Keep your answer concise and well-structured

Answer:"""
