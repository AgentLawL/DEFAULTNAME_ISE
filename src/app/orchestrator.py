"""
Agent Orchestrator - Main Coordination Layer

Coordinates execution of all agents based on PlanningAgent's execution plan.
This is the entry point for the agentic RAG system.

CRITICAL: NO mock data - all agents return real data only
"""
import asyncio
import time as time_module
import traceback
import hashlib
import json
from typing import Dict, Any, List, Optional, Tuple
from cachetools import TTLCache
from .agents.base import AgentBase, AgentResult, FinalResponse, ExecutionPlan
from .agents.planning_agent import PlanningAgent
from .agents.search_agent import SearchAgent
from .agents.navigation_agent import NavigationAgent
from .agents.data_processing_agent import DataProcessingAgent
from .agents.synthesis_agent import SynthesisAgent
from .agents.financial_data_agent import FinancialDataAgent
from .agents.weather_agent import WeatherAgent
from .utils.logger import get_logger
from .utils.task_attribution import TaskAttributionTracker
from .. import config


class AgentOrchestrator:
    """
    Main orchestrator for agentic RAG system

    Workflow:
    1. PlanningAgent analyzes query and creates execution plan
    2. Execute plan steps sequentially/parallel based on dependencies
    3. Track all results and errors
    4. SynthesisAgent generates final response
    5. Return to user with full transparency (including errors)

    CRITICAL: All errors are displayed to user, no suppression
    """

    def __init__(
        self,
        planning_agent: PlanningAgent,
        search_agent: SearchAgent,
        navigation_agent: NavigationAgent,
        data_processing_agent: DataProcessingAgent,
        synthesis_agent: SynthesisAgent,
        financial_data_agent: FinancialDataAgent,
        weather_agent: WeatherAgent
    ):
        self.planning_agent = planning_agent
        self.synthesis_agent = synthesis_agent
        self.agents: Dict[str, AgentBase] = {
            "PlanningAgent": planning_agent,
            "SearchAgent": search_agent,
            "NavigationAgent": navigation_agent,
            "DataProcessingAgent": data_processing_agent,
            "SynthesisAgent": synthesis_agent,
            "FinancialDataAgent": financial_data_agent,
            "WeatherAgent": weather_agent
        }
        self.execution_log: List[Dict[str, Any]] = []
        self.logger = get_logger()  # 异步非阻塞日志系统

        # Initialize task attribution tracker for parallel execution monitoring
        self.task_tracker = TaskAttributionTracker()

        # Initialize query result cache
        self.query_cache_ttl = getattr(config, 'QUERY_RESULT_CACHE_TTL', 1800)  # Default 30 minutes
        self.query_cache_maxsize = getattr(config, 'QUERY_CACHE_MAXSIZE', 200)
        self.query_cache = TTLCache(maxsize=self.query_cache_maxsize, ttl=self.query_cache_ttl)
        print(f"✅ AgentOrchestrator initialized with query cache (TTL: {self.query_cache_ttl}s, MaxSize: {self.query_cache_maxsize})")

    def _generate_query_cache_key(
        self,
        query: str,
        conversation_history: Optional[List[dict]] = None
    ) -> str:
        """
        Generate cache key for complete query result
        
        Args:
            query: User query
            conversation_history: Optional conversation context
        
        Returns:
            str: Cache key (hash of query + conversation history)
        """
        # Create normalized cache data
        cache_data = {
            "query": query.strip().lower(),  # Normalize query (lowercase, strip)
            "conversation_history": conversation_history or []
        }
        
        # Generate hash from JSON string
        cache_str = json.dumps(cache_data, sort_keys=True, ensure_ascii=False)
        cache_key = hashlib.sha256(cache_str.encode('utf-8')).hexdigest()
        return f"query:{cache_key}"

    def clear_query_cache(self):
        """Clear all cached query results"""
        self.query_cache.clear()
        print("🗑️  Query result cache cleared")

    async def execute_query(
        self,
        query: str,
        conversation_history: Optional[List[dict]] = None,
        start_time: Optional[float] = None,
        llm_model: Optional[str] = "cerebras"
    ) -> Tuple[Dict[str, Any], Optional[float]]:
        """
        Execute user query through agentic RAG system with caching

        Args:
            query: User's query
            conversation_history: Optional conversation context
            start_time: Optional start time for calculating search_time
            llm_model: LLM model to use (cerebras, deepseek, claude)

        Returns:
            Tuple of (FinalResponse dictionary, search_time)
            search_time is the time from query start to search completion (before SynthesisAgent)
        """
        import time as time_module
        try:
            conversation_history = conversation_history or []
            if start_time is None:
                start_time = time_module.time()
            
            # Check query result cache first
            cache_key = self._generate_query_cache_key(query, conversation_history)
            if cache_key in self.query_cache:
                cached_result = self.query_cache[cache_key]
                print(f"\n{'='*80}")
                print(f"💾 Query cache HIT for: {query}")
                print(f"⚡ Returning cached result (saved ~{cached_result.get('cached_time_saved', 0):.2f}s)")
                print(f"{'='*80}\n")
                
                # Return cached result with updated timestamps
                cached_result_copy = cached_result.copy()
                cached_result_copy['from_cache'] = True
                cached_result_copy['cache_key'] = cache_key
                # search_time is already in cached result
                return cached_result_copy, cached_result.get('search_time')
            
            # Cache miss - proceed with normal execution
            print(f"\n{'='*80}")
            print(f"🚀 AgentOrchestrator starting query: {query}")
            print(f"🌐 Query cache miss - executing full pipeline")
            print(f"{'='*80}\n")
            
            # 开始记录查询（非阻塞，仅内存操作）
            query_id = time_module.time()
            self.logger.start_query(query, str(query_id))

            # Step 1: Planning Agent creates execution plan
            print("📋 Step 1: Creating execution plan...")
            step_start = time_module.time()
            planning_result = await self.planning_agent.execute({
                "query": query,
                "conversation_history": conversation_history,
                "llm_model": llm_model
            })
            step_duration = time_module.time() - step_start
            
            # 记录 planning 步骤（非阻塞，不影响时间测量）
            self.logger.log_workflow_step(
                step_name="PlanningAgent",
                step_type="planning",
                input_data={"query": query, "conversation_history": conversation_history},
                output_data=planning_result.to_dict() if hasattr(planning_result, 'to_dict') else {"data": str(planning_result.data)},
                duration=step_duration,
                success=planning_result.success,
                error=planning_result.error if not planning_result.success else None
            )

            if not planning_result.success:
                # Planning failed - return error
                import time as time_module
                error_search_time = time_module.time() - start_time if start_time else None
                return self._create_error_response(
                    query,
                    f"Planning failed: {planning_result.error}",
                    [planning_result]
                ), error_search_time

            # Extract execution plan
            plan_data = planning_result.data
            execution_steps = plan_data["plan"]["steps"]

            print(f"✅ Created plan with {len(execution_steps)} steps")
            self._log_execution("planning", planning_result)

            # Step 2: Execute plan steps
            print(f"\n🔄 Step 2: Executing {len(execution_steps)} agent steps...")
            agent_results = await self._execute_plan_steps(execution_steps)

            print(f"✅ Completed {len(agent_results)} agent executions")
            
            # 记录所有 agent 执行结果（非阻塞，不影响时间测量）
            for agent_result in agent_results:
                self.logger.log_agent_execution(
                    agent_name=agent_result.agent_name,
                    input_data=agent_result.metadata.get('input', {}),
                    result=agent_result.data,
                    has_real_data=agent_result.has_real_data,
                    error=agent_result.error
                )

            # Record search time BEFORE SynthesisAgent (Mean Search Time: from query to search completion)
            # This is the time from receiving query to completing search (getting info for LLM)
            # 关键：在时间测量点之前，所有日志操作都是非阻塞的，不影响时间
            search_time = time_module.time() - start_time

            # Step 3: Synthesis Agent generates final response
            print("\n✍️  Step 3: Generating final response...")

            # Check if this is a direct answer (e.g., simple calculation)
            analysis = plan_data["analysis"]
            intent = analysis.get("intent", "")
            direct_answer = None

            if intent == "direct_answer" and analysis.get("sub_queries"):
                # Extract the direct answer from sub_queries
                direct_answer = analysis["sub_queries"][0] if analysis["sub_queries"] else None
                print(f"💡 Detected direct answer intent: {direct_answer}")

            synthesis_start = time_module.time()
            synthesis_result = await self.synthesis_agent.execute({
                "original_query": query,
                "agent_results": agent_results,
                "output_format": analysis.get("output_format", "text"),
                "conversation_history": conversation_history,
                "direct_answer": direct_answer,
                "llm_model": llm_model
            })
            synthesis_duration = time_module.time() - synthesis_start
            
            # 记录 synthesis 步骤（非阻塞）
            self.logger.log_workflow_step(
                step_name="SynthesisAgent",
                step_type="synthesis",
                input_data={"original_query": query, "num_agent_results": len(agent_results)},
                output_data=synthesis_result.to_dict() if hasattr(synthesis_result, 'to_dict') else {"data": str(synthesis_result.data)},
                duration=synthesis_duration,
                success=synthesis_result.success,
                error=synthesis_result.error if not synthesis_result.success else None
            )

            if not synthesis_result.success:
                # Synthesis failed - return error with partial results
                # search_time already recorded before synthesis
                return self._create_error_response(
                    query,
                    f"Response generation failed: {synthesis_result.error}",
                    agent_results + [synthesis_result]
                ), search_time

            print("✅ Response generation completed")
            self._log_execution("synthesis", synthesis_result)

            # Extract final response
            final_response = synthesis_result.data

            print(f"\n{'='*80}")
            print(f"✅ AgentOrchestrator completed successfully")
            print(f"{'='*80}\n")
            
            # 记录查询完成（非阻塞）
            total_duration = time_module.time() - start_time
            self.logger.end_query(
                success=True,
                total_duration=total_duration,
                summary={
                    "num_steps": len(execution_steps),
                    "num_agents": len(agent_results),
                    "search_time": search_time,
                    "total_time": total_duration
                }
            )

            # Get task attribution summary
            execution_summary = self.task_tracker.get_execution_summary()

            # Log performance gains
            if execution_summary['speedup_factor'] > 1.0:
                print(f"⚡ Parallel execution speedup: {execution_summary['speedup_factor']}x faster")
                print(f"💾 Time saved: {execution_summary['time_saved_ms']:.0f}ms ({execution_summary['parallelization_efficiency']:.1f}% efficiency)")

            # Add metadata to final response for caching
            final_response_with_metadata = final_response.copy()
            final_response_with_metadata['search_time'] = search_time
            final_response_with_metadata['total_time'] = total_duration
            final_response_with_metadata['cached_time_saved'] = total_duration  # For cache hit comparison
            final_response_with_metadata['from_cache'] = False
            final_response_with_metadata['execution_attribution'] = execution_summary  # Add attribution data

            # Cache the complete query result
            self.query_cache[cache_key] = final_response_with_metadata
            print(f"💾 Cached query result (key: {cache_key[:16]}...)")

            return final_response, search_time

        except Exception as e:
            print(f"\n❌ AgentOrchestrator error: {str(e)}")
            import traceback
            error_traceback = traceback.format_exc()
            
            # 记录错误（非阻塞）
            self.logger.log_error(
                error_type=type(e).__name__,
                error_message=str(e),
                traceback_str=error_traceback,
                context={"query": query}
            )

            import time as time_module
            error_search_time = time_module.time() - start_time if start_time else None
            return {
                "query": query,
                "answer": f"System error occurred: {str(e)}",
                "sources": [],
                "has_data": False,
                "agent_execution_summary": {
                    "total_agents": 0,
                    "successful_agents": 0,
                    "failed_agents": 0,
                    "errors": [str(e)]
                },
                "error": str(e),
                "error_traceback": error_traceback
            }, error_search_time

    def _create_parallel_batches(self, steps: List[Dict[str, Any]]) -> List[List[Dict[str, Any]]]:
        """
        Group steps into parallel batches using dependency graph analysis

        NEW: Intelligent parallel scheduling based on actual dependencies
        - Automatically detects which steps can run in parallel
        - Uses topological sorting for optimal batch creation
        - No hardcoded agent type restrictions

        Algorithm:
        1. Build dependency graph from step.depends_on field
        2. Find all steps with satisfied dependencies
        3. Group them into parallel batches
        4. Repeat until all steps scheduled

        Args:
            steps: List of execution steps from plan

        Returns:
            List of batches, where each batch contains steps that can run in parallel
        """
        # Filter out SynthesisAgent (handled separately)
        non_synthesis_steps = [s for s in steps if s["agent_name"] != "SynthesisAgent"]

        if not non_synthesis_steps:
            return []

        # Build dependency tracking
        batches = []
        completed = set()  # Set of completed step indices
        remaining = {s["index"]: s for s in non_synthesis_steps}  # Map of index -> step

        iteration = 0
        max_iterations = len(non_synthesis_steps) + 1  # Safety limit

        while remaining and iteration < max_iterations:
            iteration += 1

            # Find all steps whose dependencies are satisfied
            ready_steps = []
            for step_idx, step in list(remaining.items()):
                depends_on = step.get("depends_on")

                # Check if dependencies are satisfied
                if depends_on is None or depends_on in completed:
                    ready_steps.append(step)
                    del remaining[step_idx]

            if not ready_steps:
                # No steps ready but remaining steps exist = circular dependency
                # Fallback: run remaining steps sequentially
                print(f"⚠️  Warning: Possible circular dependency detected, running remaining steps sequentially")
                for step in remaining.values():
                    batches.append([step])
                break

            # All ready steps can run in parallel
            batches.append(ready_steps)

            # Mark these steps as completed
            for step in ready_steps:
                completed.add(step["index"])

        # Log batching strategy
        if len(batches) == 1:
            print(f"⚡ Parallel Execution: {len(batches[0])} agents in 1 batch (all parallel)")
        else:
            parallel_count = sum(1 for batch in batches if len(batch) > 1)
            total_agents = sum(len(batch) for batch in batches)
            print(f"⚡ Smart Batching: {total_agents} agents in {len(batches)} batches ({parallel_count} parallel, {len(batches) - parallel_count} sequential)")

        return batches

    async def _execute_single_step(
        self,
        step: Dict[str, Any],
        step_outputs: Dict[int, AgentResult],
        task_id: Optional[str] = None
    ) -> AgentResult:
        """
        Execute a single agent step

        Args:
            step: Step dictionary with agent_name, params, etc.
            step_outputs: Dictionary of previous step results

        Returns:
            AgentResult from executing the step
        """
        step_index = step["index"]
        agent_name = step["agent_name"]
        params = step["params"].copy()  # Copy to avoid modifying original
        is_critical = step.get("is_critical", False)
        depends_on = step.get("depends_on")

        print(f"    ▶ {agent_name} (step {step_index + 1})")

        # Check if dependency completed successfully
        if depends_on is not None and depends_on in step_outputs:
            dep_result = step_outputs[depends_on]
            if not dep_result.success and is_critical:
                # Critical dependency failed, skip this step
                print(f"      ⚠️  Skipping - critical dependency failed")
                return AgentResult(
                    agent_name=agent_name,
                    success=False,
                    data=None,
                    has_real_data=False,
                    error="Critical dependency failed"
                )

            # For DataProcessingAgent, pass previous results as input
            if agent_name == "DataProcessingAgent":
                if "data" not in params:
                    params["data"] = dep_result.data

        # Get agent
        agent = self.agents.get(agent_name)
        if not agent:
            print(f"      ❌ Agent not found: {agent_name}")
            return AgentResult(
                agent_name=agent_name,
                success=False,
                data=None,
                has_real_data=False,
                error=f"Agent not found: {agent_name}"
            )

        # Execute agent
        try:
            result = await agent.execute(params)

            # Add task attribution metadata to result
            if task_id:
                attribution_metadata = self.task_tracker.get_task_metadata(task_id)
                result.metadata.update(attribution_metadata)

            if result.success:
                print(f"      ✅ Success - has_real_data={result.has_real_data}")
            else:
                print(f"      ❌ Failed - {result.error}")

            self._log_execution(agent_name, result)
            return result

        except Exception as e:
            print(f"      ❌ Exception: {str(e)}")
            error_result = agent.handle_error(e, params)

            # Add task attribution metadata to error result
            if task_id:
                attribution_metadata = self.task_tracker.get_task_metadata(task_id)
                error_result.metadata.update(attribution_metadata)

            self._log_execution(agent_name, error_result)
            return error_result

    async def _execute_plan_steps(self, steps: List[Dict[str, Any]]) -> List[AgentResult]:
        """
        Execute plan steps with intelligent parallel execution and task attribution tracking

        Args:
            steps: List of execution steps from plan

        Returns:
            List of AgentResult from executed agents
        """
        results: List[AgentResult] = []
        step_outputs: Dict[int, AgentResult] = {}

        # Reset task tracker for this query
        self.task_tracker.reset()

        # Create parallel batches using dependency graph
        batches = self._create_parallel_batches(steps)

        if not batches:
            return results

        # Execute batches with attribution tracking
        for batch_idx, batch in enumerate(batches):
            batch_id = batch_idx
            batch_size = len(batch)

            # Start tracking batch
            task_ids = []
            agent_names = []

            # Start tracking tasks in this batch
            for position, step in enumerate(batch):
                task_id = self.task_tracker.start_task(
                    step_index=step["index"],
                    agent_name=step["agent_name"],
                    batch_id=batch_id,
                    batch_position=position,
                    batch_size=batch_size,
                    depends_on_index=step.get("depends_on")
                )
                task_ids.append(task_id)
                agent_names.append(step["agent_name"])

            # Start batch tracking
            self.task_tracker.start_batch(batch_id, task_ids, agent_names)

            if len(batch) == 1:
                # Single step - execute normally
                print(f"\n  🔹 Batch {batch_idx + 1}: Sequential")
                step = batch[0]
                task_id = task_ids[0]

                result = await self._execute_single_step(step, step_outputs, task_id)
                results.append(result)
                step_outputs[step["index"]] = result

                # Complete task tracking
                self.task_tracker.complete_task(
                    task_id,
                    success=result.success,
                    has_real_data=result.has_real_data,
                    error=result.error
                )
            else:
                # Multiple steps - execute in parallel using asyncio.gather
                print(f"\n  ⚡ Batch {batch_idx + 1}: Parallel ({len(batch)} agents)")

                # Create tasks for parallel execution (with task_id)
                tasks = [
                    self._execute_single_step(step, step_outputs, task_id)
                    for step, task_id in zip(batch, task_ids)
                ]

                # Execute in parallel
                batch_results = await asyncio.gather(*tasks)

                # Store results and complete tracking
                for step, result, task_id in zip(batch, batch_results, task_ids):
                    results.append(result)
                    step_outputs[step["index"]] = result

                    # Complete task tracking
                    self.task_tracker.complete_task(
                        task_id,
                        success=result.success,
                        has_real_data=result.has_real_data,
                        error=result.error
                    )

            # Complete batch tracking
            self.task_tracker.complete_batch(batch_id)

        return results

    async def _execute_plan_steps_OLD_SEQUENTIAL(self, steps: List[Dict[str, Any]]) -> List[AgentResult]:
        """
        OLD IMPLEMENTATION: Execute plan steps sequentially (kept for reference)

        Args:
            steps: List of execution steps from plan

        Returns:
            List of AgentResult from executed agents
        """
        results: List[AgentResult] = []
        step_outputs: Dict[int, AgentResult] = {}

        for step in steps:
            step_index = step["index"]
            agent_name = step["agent_name"]
            params = step["params"]
            is_critical = step.get("is_critical", False)
            depends_on = step.get("depends_on")

            print(f"\n  ▶ Step {step_index + 1}: {agent_name}")
            print(f"    Params: {params}")

            # Skip SynthesisAgent here (handled separately)
            if agent_name == "SynthesisAgent":
                continue

            # Check if dependency completed successfully
            if depends_on is not None and depends_on in step_outputs:
                dep_result = step_outputs[depends_on]
                if not dep_result.success and is_critical:
                    # Critical dependency failed, skip this step
                    print(f"    ⚠️  Skipping - critical dependency failed")
                    continue

                # For DataProcessingAgent, pass previous results as input
                if agent_name == "DataProcessingAgent":
                    if "data" not in params:
                        params["data"] = dep_result.data

            # Get agent
            agent = self.agents.get(agent_name)
            if not agent:
                print(f"    ❌ Agent not found: {agent_name}")
                error_result = AgentResult(
                    agent_name=agent_name,
                    success=False,
                    data=None,
                    has_real_data=False,
                    error=f"Agent not found: {agent_name}"
                )
                results.append(error_result)
                step_outputs[step_index] = error_result
                continue

            # Execute agent
            try:
                result = await agent.execute(params)
                results.append(result)
                step_outputs[step_index] = result

                if result.success:
                    print(f"    ✅ Success - has_real_data={result.has_real_data}")
                else:
                    print(f"    ❌ Failed - {result.error}")

                self._log_execution(agent_name, result)

            except Exception as e:
                print(f"    ❌ Exception: {str(e)}")
                error_result = agent.handle_error(e, params)
                results.append(error_result)
                step_outputs[step_index] = error_result
                self._log_execution(agent_name, error_result)

        return results

    def _create_error_response(
        self,
        query: str,
        error_message: str,
        agent_results: List[AgentResult]
    ) -> Dict[str, Any]:
        """
        Create error response with transparency

        Args:
            query: Original query
            error_message: Error message
            agent_results: Results from agents (may be partial)

        Returns:
            Error response dictionary
        """
        # Extract any successful results
        successful_data = []
        for result in agent_results:
            if result.success and result.has_real_data:
                successful_data.append(result.data)

        # Create execution summary
        execution_summary = {
            "total_agents": len(agent_results),
            "successful_agents": sum(1 for r in agent_results if r.success),
            "failed_agents": sum(1 for r in agent_results if not r.success),
            "agents_executed": [r.agent_name for r in agent_results],
            "has_real_data": False
        }

        # Collect all errors
        errors = [r.error for r in agent_results if r.error]
        errors.append(error_message)
        execution_summary["errors"] = errors

        # Collect error tracebacks
        error_tracebacks = [
            f"{r.agent_name}: {r.error_traceback}"
            for r in agent_results
            if r.error_traceback
        ]

        return {
            "query": query,
            "answer": f"Unable to complete query: {error_message}",
            "sources": [],
            "has_data": False,
            "agent_execution_summary": execution_summary,
            "error": error_message,
            "error_tracebacks": error_tracebacks,
            "partial_results": successful_data if successful_data else None
        }

    def _log_execution(self, stage: str, result: AgentResult):
        """Log execution for debugging"""
        log_entry = {
            "stage": stage,
            "agent": result.agent_name,
            "success": result.success,
            "has_real_data": result.has_real_data,
            "error": result.error,
            "timestamp": result.timestamp
        }
        self.execution_log.append(log_entry)

    def get_execution_summary(self) -> Dict[str, Any]:
        """
        Get summary of all agent executions

        Returns:
            Summary of executions
        """
        return {
            "total_executions": len(self.execution_log),
            "executions": self.execution_log,
            "agents_summary": {
                agent_name: agent.get_execution_summary()
                for agent_name, agent in self.agents.items()
            }
        }

    def reset(self):
        """Reset execution log"""
        self.execution_log = []
