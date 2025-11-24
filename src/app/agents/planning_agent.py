"""
Planning Agent - Primary Orchestrator

This agent analyzes user queries using LLM and coordinates other agents.
It decides which tools to call, how many times, and in what order.

CRITICAL: NO mock data - all decisions based on real LLM analysis
"""
from typing import Dict, Any, List, Optional
from .base import AgentBase, AgentResult, QueryAnalysis, ExecutionPlan
from ..services.llm_service import LLMService
import json


class PlanningAgent(AgentBase):
    """
    Primary decision-making agent that orchestrates all other agents

    Uses LLM to:
    1. Analyze query intent
    2. Decompose complex queries
    3. Select appropriate tools/agents
    4. Determine execution order
    5. Aggregate results
    """

    def __init__(self, llm_service: LLMService, available_agents: Dict[str, AgentBase]):
        super().__init__()
        self.llm = llm_service
        self.agents = available_agents

    @property
    def agent_name(self) -> str:
        return "PlanningAgent"

    @property
    def agent_type(self) -> str:
        return "coordinator"

    @property
    def capabilities(self) -> List[str]:
        return [
            "query_analysis",
            "intent_detection",
            "task_decomposition",
            "agent_orchestration",
            "result_aggregation"
        ]

    async def execute(self, input_data: Dict[str, Any]) -> AgentResult:
        """
        Analyze query and create execution plan

        Args:
            input_data: {
                "query": str,
                "conversation_history": List[dict] (optional),
                "llm_model": str (optional, defaults to "cerebras")
            }

        Returns:
            AgentResult with execution plan
        """
        try:
            self.validate_input(input_data)

            query = input_data["query"]
            conversation_history = input_data.get("conversation_history", [])
            llm_model = input_data.get("llm_model", "cerebras")

            print(f"🧠 PlanningAgent analyzing query: {query}")

            # Step 1: Analyze query with LLM
            analysis = await self._analyze_query_with_llm(query, conversation_history, llm_model)

            # Step 2: Create execution plan
            plan = self._create_execution_plan(query, analysis)

            # Return plan for execution by orchestrator
            result = AgentResult(
                agent_name=self.agent_name,
                success=True,
                data={
                    "query": query,
                    "analysis": analysis.__dict__,
                    "plan": {
                        "steps": plan.steps,
                        "expected_agents": plan.expected_agents
                    }
                },
                has_real_data=True,
                metadata={
                    "intent": analysis.intent,
                    "num_steps": len(plan.steps),
                    "confidence": analysis.confidence
                }
            )

            self.execution_history.append(result)
            print(f"✅ Created execution plan with {len(plan.steps)} steps")

            return result

        except Exception as e:
            return self.handle_error(e, input_data)

    async def _analyze_query_with_llm(
        self,
        query: str,
        conversation_history: List[dict],
        llm_model: str = "cerebras"
    ) -> QueryAnalysis:
        """
        Use LLM to analyze the query and determine strategy

        CRITICAL: This uses real LLM API call, not mock data

        Args:
            query: User's query
            conversation_history: Previous conversation context
            llm_model: LLM model to use (cerebras, deepseek, claude)

        Returns:
            QueryAnalysis with structured plan
        """
        # Build analysis prompt
        prompt = self._build_analysis_prompt(query, conversation_history)

        # Call LLM with specified model
        response = self.llm.chat(
            prompt,
            temperature=0.3,  # Lower temperature for structured output
            max_tokens=1000,
            model_provider=llm_model
        )

        # Parse LLM response
        try:
            # Extract JSON from response
            analysis_data = self._extract_json_from_response(response)

            # Create QueryAnalysis object
            analysis = QueryAnalysis(
                intent=analysis_data.get("intent", "unknown"),
                sub_queries=analysis_data.get("sub_queries", [query]),
                tools_required=analysis_data.get("tools_required", []),
                processing_steps=analysis_data.get("processing_steps", []),
                output_format=analysis_data.get("output_format", "text"),
                confidence=analysis_data.get("confidence", 0.8)
            )

            return analysis

        except Exception as e:
            print(f"⚠️  Failed to parse LLM response, using fallback: {e}")
            # Fallback: simple single-step plan
            return QueryAnalysis(
                intent="search",
                sub_queries=[query],
                tools_required=[{"agent": "SearchAgent", "calls": 1}],
                processing_steps=["search", "synthesize"],
                output_format="text",
                confidence=0.5
            )

    def _build_analysis_prompt(
        self,
        query: str,
        conversation_history: List[dict]
    ) -> str:
        """Build prompt for LLM query analysis"""

        prompt = f"""Analyze the following user query and provide a structured execution plan.

User Query: "{query}"

Available Agents and their capabilities:
- SearchAgent: Web search using real APIs (SerpAPI, DuckDuckGo)
- FinancialDataAgent: Historical stock data with OHLC prices for multiple days (use for stock queries with time periods like "past 5 days", "last month")
- NavigationAgent: Google Maps places, navigation, directions
- WeatherAgent: Current weather and forecasts using OpenWeatherMap API (use for weather queries like "weather in Tokyo", "forecast for tomorrow")
- DataProcessingAgent: Compare, rank, filter, analyze data (ONLY use when you have data to process)
- SynthesisAgent: Generate final natural language response

CRITICAL INSTRUCTIONS FOR SIMPLE MATH/CALCULATIONS:
- For simple arithmetic queries (e.g., "what is 12 * 23", "2 + 2", "100 / 5"), DO NOT use any agents
- Set intent to "direct_answer" and provide the calculation result directly
- Only use SynthesisAgent to format the answer nicely
- Example: For "what is 12 * 23", compute 12 × 23 = 276 and use SynthesisAgent to present it

CRITICAL INSTRUCTIONS FOR STOCK QUERIES:
- For ANY query asking about stock prices/data over a time period (e.g., "past 5 days", "last month", "last week"), use FinancialDataAgent
- Extract the stock symbol from the query (company name or ticker like IBM, NVDA, AAPL, etc.)
- Convert time periods to yfinance format: "5 days"/"5days" → "5d", "1 month" → "1mo", "1 week" → "1wk", "1 year" → "1y"
- Always provide both "symbol" and "period" parameters to FinancialDataAgent
- Set output_format to "financial_table" for historical stock data queries

CRITICAL INSTRUCTIONS FOR WEATHER QUERIES:
- For ANY query asking about weather (e.g., "weather in Tokyo", "forecast for New York tomorrow", "temperature in Paris"), use WeatherAgent
- Extract the city name from the query
- Extract date if specified (today, tomorrow, yesterday, or specific date)
- Provide "city" and optional "date" parameters to WeatherAgent
- Set output_format to "weather" for weather queries

Your task:
1. Identify the primary intent (search, compare, navigate, analyze, etc.)
2. Break down complex queries into sub-queries if needed
3. Determine which agents to use and how many times
4. Define processing steps
5. Specify output format

Output your analysis as JSON:
{{
    "intent": "search|compare|navigate|analyze|multi_step",
    "sub_queries": ["sub-query 1", "sub-query 2", ...],
    "tools_required": [
        {{"agent": "AgentName", "calls": number, "params": {{}}}},
        ...
    ],
    "processing_steps": ["step1", "step2", ...],
    "output_format": "text|comparison_table|list|navigation",
    "confidence": 0.0-1.0
}}

Examples:

Query: "Nvidia stock for past 5 days"
Analysis:
{{
    "intent": "financial_historical",
    "sub_queries": ["Nvidia stock historical data"],
    "tools_required": [
        {{"agent": "FinancialDataAgent", "calls": 1, "params": {{"symbol": "NVDA", "period": "5d"}}}}
    ],
    "processing_steps": ["get_historical_data", "synthesize"],
    "output_format": "financial_table",
    "confidence": 0.95
}}

Query: "Compare NVIDIA and AMD stock prices over last month"
Analysis:
{{
    "intent": "compare",
    "sub_queries": ["NVIDIA stock last month", "AMD stock last month"],
    "tools_required": [
        {{"agent": "FinancialDataAgent", "calls": 2, "params": {{"period": "1mo"}}}},
        {{"agent": "DataProcessingAgent", "calls": 1, "params": {{"operation": "compare"}}}}
    ],
    "processing_steps": ["get_historical_data", "compare_data", "synthesize"],
    "output_format": "comparison_table",
    "confidence": 0.95
}}

Query: "Find coffee shops near Times Square and navigate to the highest rated one"
Analysis:
{{
    "intent": "multi_step",
    "sub_queries": ["coffee shops near Times Square", "navigation to selected place"],
    "tools_required": [
        {{"agent": "NavigationAgent", "calls": 1, "params": {{"action": "search"}}}},
        {{"agent": "DataProcessingAgent", "calls": 1, "params": {{"operation": "rank"}}}},
        {{"agent": "NavigationAgent", "calls": 1, "params": {{"action": "navigate"}}}}
    ],
    "processing_steps": ["search_places", "rank_by_rating", "get_navigation", "synthesize"],
    "output_format": "navigation",
    "confidence": 0.9
}}

Query: "What's the weather in Tokyo?"
Analysis:
{{
    "intent": "weather",
    "sub_queries": ["current weather in Tokyo"],
    "tools_required": [
        {{"agent": "WeatherAgent", "calls": 1, "params": {{"city": "Tokyo"}}}}
    ],
    "processing_steps": ["get_weather", "synthesize"],
    "output_format": "weather",
    "confidence": 0.95
}}

Query: "what is 12 * 23"
Analysis:
{{
    "intent": "direct_answer",
    "sub_queries": ["12 multiplied by 23 equals 276"],
    "tools_required": [
        {{"agent": "SynthesisAgent", "calls": 1, "params": {{"answer": "276", "calculation": "12 × 23 = 276"}}}}
    ],
    "processing_steps": ["compute_directly", "synthesize"],
    "output_format": "text",
    "confidence": 1.0
}}

Now analyze this query and respond with ONLY the JSON structure:
"""

        return prompt

    def _extract_json_from_response(self, response: str) -> Dict:
        """Extract JSON from LLM response"""
        # Try to find JSON in response
        import re

        # Look for JSON object
        json_match = re.search(r'\{[\s\S]*\}', response)
        if json_match:
            json_str = json_match.group(0)
            return json.loads(json_str)
        else:
            # Try to parse entire response as JSON
            return json.loads(response)

    def _create_execution_plan(
        self,
        query: str,
        analysis: QueryAnalysis
    ) -> ExecutionPlan:
        """
        Create execution plan from query analysis

        Args:
            query: Original query
            analysis: QueryAnalysis from LLM

        Returns:
            ExecutionPlan with steps to execute
        """
        steps = []

        # Convert tools_required into execution steps
        for idx, tool in enumerate(analysis.tools_required):
            agent_name = tool.get("agent")
            num_calls = tool.get("calls", 1)
            params = tool.get("params", {})

            # Create steps for each call
            for call_idx in range(num_calls):
                # Determine real dependencies (not false sequential dependencies)
                depends_on = None
                if agent_name == "DataProcessingAgent":
                    # DataProcessingAgent depends on previous data-fetching agents
                    # Find the last non-DataProcessingAgent step
                    for prev_step in reversed(steps):
                        if prev_step["agent_name"] != "DataProcessingAgent":
                            depends_on = prev_step["index"]
                            break
                # Independent agents (SearchAgent, FinancialDataAgent, WeatherAgent, NavigationAgent)
                # have no dependencies - they can run in parallel

                step = {
                    "index": len(steps),
                    "agent_name": agent_name,
                    "params": params.copy(),
                    "is_critical": idx == 0,  # First tool is critical
                    "depends_on": depends_on  # Only real dependencies
                }

                # Add sub-query if available
                if call_idx < len(analysis.sub_queries):
                    step["params"]["query"] = analysis.sub_queries[call_idx]

                steps.append(step)

        # Always add SynthesisAgent as final step
        # SynthesisAgent depends on ALL previous steps (orchestrator will handle this)
        # Setting depends_on to last step ensures it runs after everything else
        steps.append({
            "index": len(steps),
            "agent_name": "SynthesisAgent",
            "params": {
                "original_query": query,
                "output_format": analysis.output_format
            },
            "is_critical": True,
            "depends_on": steps[-1]["index"] if steps else None  # Depends on last step to ensure it's final
        })

        plan = ExecutionPlan(
            query=query,
            analysis=analysis,
            steps=steps,
            expected_agents=list(set(s["agent_name"] for s in steps))
        )

        return plan

    def validate_input(self, input_data: Dict[str, Any]) -> bool:
        """Validate planning agent input"""
        super().validate_input(input_data)

        if "query" not in input_data:
            raise ValueError("Input must contain 'query' field")

        if not isinstance(input_data["query"], str):
            raise ValueError("Query must be a string")

        if len(input_data["query"].strip()) == 0:
            raise ValueError("Query cannot be empty")

        return True
