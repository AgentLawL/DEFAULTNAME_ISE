"""
Synthesis Agent - Final Response Generation

Generates natural language responses from agent results using LLM.
Combines results from multiple agents into coherent answers with proper sources.

CRITICAL: Uses real LLM API - no fabricated responses
"""
from typing import Dict, Any, List
from .base import AgentBase, AgentResult, FinalResponse
from ..services.llm_service import LLMService


class SynthesisAgent(AgentBase):
    """
    Response synthesis agent using real LLM

    Capabilities:
    - Generate natural language responses from structured data
    - Extract and format sources from agent results
    - Create comparison tables, lists, and formatted outputs
    - Aggregate multiple agent results into coherent answer

    CRITICAL: Uses real LLM API (DeepSeek) - no mock responses
    """

    def __init__(self, llm_service: LLMService):
        super().__init__()
        self.llm = llm_service

    @property
    def agent_name(self) -> str:
        return "SynthesisAgent"

    @property
    def agent_type(self) -> str:
        return "coordinator"

    @property
    def capabilities(self) -> List[str]:
        return [
            "response_generation",
            "source_extraction",
            "formatting",
            "aggregation",
            "summarization"
        ]

    async def execute(self, input_data: Dict[str, Any]) -> AgentResult:
        """
        Generate final response from agent results

        Args:
            input_data: {
                "original_query": str,
                "agent_results": List[AgentResult],
                "output_format": "text"|"comparison_table"|"list"|"navigation",
                "conversation_history": List[dict] (optional)
            }

        Returns:
            AgentResult with FinalResponse
        """
        try:
            self.validate_input(input_data)

            original_query = input_data["original_query"]
            agent_results = input_data["agent_results"]
            output_format = input_data.get("output_format", "text")
            conversation_history = input_data.get("conversation_history", [])
            direct_answer = input_data.get("direct_answer")
            llm_model = input_data.get("llm_model", "cerebras")

            print(f"✍️  SynthesisAgent generating response for: {original_query}")

            # Extract sources from agent results
            sources = self._extract_sources(agent_results)

            # Filter successful results with real data
            valid_results = [
                r for r in agent_results
                if r.success and r.has_real_data
            ]

            # Handle direct answers (e.g., simple calculations)
            if not valid_results and direct_answer:
                print(f"💡 Using direct answer: {direct_answer}")

                # Format the direct answer nicely
                answer = f"## 🔢 Calculation Result\n\n**{direct_answer}**"

                # Create FinalResponse
                final_response = FinalResponse(
                    query=original_query,
                    answer=answer,
                    sources=[],
                    has_data=True,
                    agent_execution_summary={
                        "total_agents": 0,
                        "successful_agents": 0,
                        "failed_agents": 0
                    }
                )

                result = AgentResult(
                    agent_name=self.agent_name,
                    success=True,
                    data=final_response.to_dict(),
                    has_real_data=True,
                    metadata={
                        "query": original_query,
                        "output_format": output_format,
                        "direct_answer": True
                    }
                )

                self.execution_history.append(result)
                print(f"✅ SynthesisAgent completed direct answer")

                return result

            if not valid_results:
                # No valid results - return error
                error_messages = [
                    r.error for r in agent_results if r.error
                ]
                return AgentResult(
                    agent_name=self.agent_name,
                    success=False,
                    data=None,
                    has_real_data=False,
                    error=f"No valid results to synthesize. Errors: {'; '.join(error_messages)}",
                    metadata={
                        "query": original_query,
                        "num_agent_results": len(agent_results)
                    }
                )

            # Generate response using LLM
            answer = self._generate_response_with_llm(
                original_query,
                valid_results,
                output_format,
                conversation_history,
                llm_model=llm_model
            )

            # Create agent execution summary
            execution_summary = self._create_execution_summary(agent_results)

            # Create FinalResponse
            final_response = FinalResponse(
                query=original_query,
                answer=answer,
                sources=sources,
                has_data=True,
                agent_execution_summary=execution_summary
            )

            result = AgentResult(
                agent_name=self.agent_name,
                success=True,
                data=final_response.to_dict(),
                has_real_data=True,
                metadata={
                    "query": original_query,
                    "output_format": output_format,
                    "num_sources": len(sources),
                    "num_agents": len(valid_results)
                }
            )

            self.execution_history.append(result)
            print(f"✅ SynthesisAgent completed response generation")

            return result

        except Exception as e:
            return self.handle_error(e, input_data)

    def _generate_response_with_llm(
        self,
        query: str,
        agent_results: List[AgentResult],
        output_format: str,
        conversation_history: List[dict],
        llm_model: str = "cerebras"
    ) -> str:
        """
        Generate natural language response using LLM

        Args:
            query: Original user query
            agent_results: List of successful agent results
            output_format: Desired output format
            conversation_history: Previous conversation context
            llm_model: LLM model to use (cerebras, deepseek, claude)

        Returns:
            Natural language response
        """
        # Build synthesis prompt
        prompt = self._build_synthesis_prompt(
            query,
            agent_results,
            output_format,
            conversation_history
        )

        # Call LLM with specified model
        response = self.llm.chat(
            prompt,
            temperature=0.7,  # Higher temperature for more natural responses
            max_tokens=2000,
            model_provider=llm_model
        )

        # Post-process to ensure Markdown quality
        response = self._ensure_markdown_quality(response)

        return response.strip()

    def _ensure_markdown_quality(self, text: str) -> str:
        """
        Post-process LLM response to ensure proper Markdown formatting

        Fixes common issues:
        - Missing blank lines between sections
        - Inconsistent spacing around headers
        - Malformed tables
        """
        import re

        # CRITICAL: Remove blank lines WITHIN tables first (tables must be contiguous)
        # Match table blocks and remove internal blank lines
        def fix_table(match):
            table_content = match.group(0)
            # Remove blank lines within the table
            table_content = re.sub(r'\n\n(?=\|)', '\n', table_content)
            return table_content

        # Find table blocks (lines starting with |) and fix them
        text = re.sub(r'(\|[^\n]+\n)+', fix_table, text)

        # Ensure blank line before headings (## or ###)
        text = re.sub(r'([^\n])\n(#{2,3} )', r'\1\n\n\2', text)

        # Ensure blank line after headings
        text = re.sub(r'(#{2,3} [^\n]+)\n([^#\n|])', r'\1\n\n\2', text)

        # Ensure blank line before lists (- or 1.), but NOT if inside a table
        text = re.sub(r'([^\n|])\n([•\-\*] )', r'\1\n\n\2', text)
        text = re.sub(r'([^\n|])\n(\d+\. )', r'\1\n\n\2', text)

        # Ensure blank line before tables (|), but NOT between table rows
        # Only add blank line if previous line is NOT a table row
        text = re.sub(r'([^\n|])\n(\|)', r'\1\n\n\2', text)

        # Ensure blank line AFTER tables (when next line is NOT a table row)
        text = re.sub(r'(\|[^\n]+)\n([^|\n])', r'\1\n\n\2', text)

        # Ensure blank line before blockquotes (>)
        text = re.sub(r'([^\n])\n(> )', r'\1\n\n\2', text)

        # Remove excessive blank lines (more than 2)
        text = re.sub(r'\n{3,}', '\n\n', text)

        return text

    def _build_synthesis_prompt(
        self,
        query: str,
        agent_results: List[AgentResult],
        output_format: str,
        conversation_history: List[dict]
    ) -> str:
        """Build prompt for LLM response synthesis with enhanced Markdown formatting"""

        # Format agent results for prompt
        results_text = ""
        for idx, result in enumerate(agent_results):
            results_text += f"\n## Agent {idx + 1}: {result.agent_name}\n"
            results_text += f"Status: {'Success' if result.success else 'Failed'}\n"
            results_text += f"Data: {self._format_data_for_prompt(result.data)}\n"
            if result.metadata:
                results_text += f"Metadata: {result.metadata}\n"

        # Build conversation context
        context = ""
        if conversation_history:
            context = "\nPrevious conversation:\n"
            for msg in conversation_history[-3:]:  # Last 3 messages
                context += f"- {msg.get('role', 'user')}: {msg.get('content', '')}\n"

        # Detect query type and use specialized template
        if output_format == "financial_table":
            return self._build_financial_prompt(query, results_text, context)
        elif output_format == "comparison_table":
            return self._build_comparison_prompt(query, results_text, context)
        elif output_format == "weather":
            return self._build_weather_prompt(query, results_text, context)
        elif any(r.agent_name == "NavigationAgent" for r in agent_results):
            return self._build_navigation_prompt(query, results_text, context)
        else:
            return self._build_general_prompt(query, results_text, context, output_format)

    def _build_financial_prompt(self, query: str, results_text: str, context: str) -> str:
        """Build specialized prompt for financial data queries"""
        return f"""Synthesize stock data for: "{query}"

{context}

Data:
{results_text}

FORMAT:
## 📊 [Symbol] Analysis

### 📈 Daily Breakdown
| Date | Open | High | Low | Close | Volume | Change |
|------|------|------|-----|-------|--------|--------|
| [Date] | **$[O]** | **$[H]** | **$[L]** | **$[C]** | **[V]** | [Icon] **[%]** |

### 📉 Period Summary
- **Starting Price:** $[Start]
- **Ending Price:** $[End]
- **Net Change:** [Icon] **$[Change] ([%])**
- **Period High:** **$[High]**
- **Period Low:** **$[Low]**

> 📊 **Insight:** [Brief trend analysis]

RULES:
- **Bold** all numbers
- Change icons: 🟢 ↑ for gains, 🔴 ↓ for losses
- Use only provided data"""

    def _build_comparison_prompt(self, query: str, results_text: str, context: str) -> str:
        """Build specialized prompt for comparison queries"""
        return f"""Compare data for: "{query}"

{context}

Data:
{results_text}

FORMAT:
## ⚖️ Comparison: [A] vs [B]

### 📊 Side-by-Side
| Metric | [A] | [B] | Winner |
|--------|-----|-----|--------|
| [Metric] | **[Value]** | **[Value]** | 🏆 [Winner] |

### 🏆 Analysis
**[A] Advantages:**
- 🟢 [Advantage with **numbers**]

**[B] Advantages:**
- 🟢 [Advantage with **numbers**]

> 📊 **Recommendation:** [Brief conclusion]

RULES:
- **Bold** all numbers
- 🟢 for advantages, 🔴 for disadvantages
- Use only provided data"""

    def _build_weather_prompt(self, query: str, results_text: str, context: str) -> str:
        """Build specialized prompt for weather queries"""
        return f"""Synthesize weather data for: "{query}"

{context}

Data:
{results_text}

FORMAT:
## 🌤️ Weather Report for [City]

### 🌡️ Current Conditions
> [Emoji] **[Description]** - **[Temp]°C** (feels like **[FeelsLike]°C**)

- 🌡️ **Temperature:** **[Temp]°C** ([TempF]°F)
- 🤔 **Feels Like:** **[FeelsLike]°C**
- 💧 **Humidity:** **[Humidity]%**
- 💨 **Wind Speed:** **[Wind] m/s**
- 🔽 **Pressure:** **[Pressure] hPa** (optional)
- 🌅 **Conditions:** [Description]

[Only if forecast data exists:]
### 📅 Forecast
| Date | Conditions | High / Low | Description |
|------|------------|------------|-------------|
| **[Date]** | [Emoji] | **[High]°C** / **[Low]°C** | [Desc] |

> 📊 **Summary:** [Brief analysis]

RULES:
- **Bold** all numbers
- Weather emojis: ☀️ clear, ⛅ partly cloudy, ☁️ cloudy, 🌧️ rain, ⛈️ storm, 🌨️ snow, 🌫️ fog
- NO forecast section if no forecast data
- Use only provided data"""

    def _build_navigation_prompt(self, query: str, results_text: str, context: str) -> str:
        """Build specialized prompt for navigation queries"""
        return f"""Synthesize location/navigation data for: "{query}"

{context}

Data:
{results_text}

FORMAT:
## 📍 [City/Area] Navigation

### 🗺️ Top Places
1. **[Name]** ⭐ **[Rating]/5**
   - 📍 [Address]
   - 🚶 **[Distance]**

### 🚗 Directions
1. [Action] **[direction]** on [Street] for **[distance]**
2. Turn **[left/right]** onto [Street]
3. Destination on **[side]** in **[distance]**

> 🎯 **Selected:** [Name] - [Reason]

RULES:
- **Bold** all distances and numbers
- Use provided data only"""

    def _build_general_prompt(self, query: str, results_text: str, context: str, output_format: str) -> str:
        """Build general prompt with enhanced Markdown formatting"""
        return f"""Synthesize answer for: "{query}"

{context}

Data:
{results_text}

FORMATTING:
- Use ## [emoji] Heading for sections (📊 🔍 💡 📈)
- **Bold** key terms, numbers, facts
- Use tables for comparisons | A | B |
- Emojis: ✅ success, ❌ fail, ⚠️ warning, ↑↓→ trends
- > Blockquotes for summaries

RULES:
- Use only provided data
- **Bold** all numbers
- Clear, concise response
- Output format: {output_format}"""

    def _format_data_for_prompt(self, data: Any) -> str:
        """Format agent data for inclusion in prompt"""
        import json

        if isinstance(data, (list, dict)):
            # Truncate very large data
            data_str = json.dumps(data, indent=2)
            if len(data_str) > 2000:
                data_str = data_str[:2000] + "\n... (truncated)"
            return data_str
        else:
            return str(data)

    def _extract_sources(self, agent_results: List[AgentResult]) -> List[Dict[str, Any]]:
        """
        Extract sources from agent results

        Args:
            agent_results: List of agent results

        Returns:
            List of source dictionaries
        """
        sources = []

        for result in agent_results:
            if not result.success or not result.has_real_data:
                continue

            # Extract sources based on agent type
            if result.agent_name == "SearchAgent":
                # Web search results
                if isinstance(result.data, list):
                    for item in result.data:
                        if isinstance(item, dict):
                            source = self._extract_search_source(item)
                            if source:
                                sources.append(source)

            elif result.agent_name == "NavigationAgent":
                # Maps/navigation results
                if isinstance(result.data, list):
                    for item in result.data:
                        if isinstance(item, dict):
                            source = self._extract_maps_source(item)
                            if source:
                                sources.append(source)

            elif result.agent_name == "FinancialDataAgent":
                # Financial/historical stock data
                if isinstance(result.data, list):
                    for item in result.data:
                        if isinstance(item, dict):
                            source = self._extract_financial_source(item)
                            if source:
                                sources.append(source)

            elif result.agent_name == "DataProcessingAgent":
                # Processed data - extract from original data if available
                if isinstance(result.data, list):
                    for item in result.data:
                        if isinstance(item, dict) and "item" in item:
                            # Ranking/comparison results contain original items
                            original_item = item["item"]
                            source = self._extract_generic_source(original_item)
                            if source:
                                sources.append(source)

        # Deduplicate sources by URL
        seen_urls = set()
        unique_sources = []
        for source in sources:
            url = source.get("url", source.get("link", ""))
            if url and url not in seen_urls:
                seen_urls.add(url)
                unique_sources.append(source)
            elif not url:
                unique_sources.append(source)

        return unique_sources

    def _extract_search_source(self, item: Dict) -> Dict[str, Any]:
        """Extract source from search result"""
        return {
            "type": "web_search",
            "title": item.get("title", ""),
            "url": item.get("link", item.get("url", "")),
            "snippet": item.get("snippet", item.get("description", "")),
            "source": item.get("source", "web")
        }

    def _extract_maps_source(self, item: Dict) -> Dict[str, Any]:
        """Extract source from maps result"""
        return {
            "type": "maps",
            "title": item.get("title", ""),
            "address": item.get("address", ""),
            "rating": item.get("rating"),
            "url": item.get("website", ""),
            "source": "google_maps"
        }

    def _extract_financial_source(self, item: Dict) -> Dict[str, Any]:
        """Extract source from financial data result"""
        symbol = item.get("symbol", "")
        period = item.get("period", "")
        return {
            "type": "financial_data",
            "title": f"{symbol} Stock Data ({period})",
            "url": f"https://finance.yahoo.com/quote/{symbol}",
            "source": "Yahoo Finance (yfinance)",
            "data_type": "historical_OHLC"
        }

    def _extract_generic_source(self, item: Dict) -> Dict[str, Any]:
        """Extract source from generic item"""
        return {
            "type": item.get("type", "unknown"),
            "title": item.get("title", item.get("name", "")),
            "url": item.get("url", item.get("link", item.get("website", ""))),
            "source": item.get("source", "unknown")
        }

    def _create_execution_summary(self, agent_results: List[AgentResult]) -> Dict[str, Any]:
        """
        Create summary of agent execution

        Args:
            agent_results: All agent results

        Returns:
            Execution summary dictionary
        """
        summary = {
            "total_agents": len(agent_results),
            "successful_agents": sum(1 for r in agent_results if r.success),
            "failed_agents": sum(1 for r in agent_results if not r.success),
            "agents_executed": [r.agent_name for r in agent_results],
            "has_real_data": all(r.has_real_data for r in agent_results if r.success)
        }

        # Add errors if any
        errors = [r.error for r in agent_results if r.error]
        if errors:
            summary["errors"] = errors

        return summary

    def validate_input(self, input_data: Dict[str, Any]) -> bool:
        """Validate synthesis agent input"""
        super().validate_input(input_data)

        if "original_query" not in input_data:
            raise ValueError("Input must contain 'original_query' field")

        if "agent_results" not in input_data:
            raise ValueError("Input must contain 'agent_results' field")

        if not isinstance(input_data["agent_results"], list):
            raise ValueError("agent_results must be a list")

        # Allow empty agent_results for direct answers (e.g., simple calculations)
        direct_answer = input_data.get("direct_answer")
        if len(input_data["agent_results"]) == 0 and not direct_answer:
            raise ValueError("agent_results cannot be empty")

        # Validate all items are AgentResult
        for result in input_data["agent_results"]:
            if not isinstance(result, AgentResult):
                raise ValueError("All items in agent_results must be AgentResult instances")

        return True
