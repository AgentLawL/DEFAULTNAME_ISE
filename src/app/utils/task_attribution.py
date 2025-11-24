"""
Task Attribution System for Parallel Execution Tracking

Tracks task execution, parallelization, and performance metrics
to enable optimization and monitoring of the orchestrator.
"""
import time
import uuid
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field, asdict
from collections import defaultdict


@dataclass
class TaskExecution:
    """Record of a single task execution"""
    task_id: str
    step_index: int
    agent_name: str
    batch_id: int
    batch_position: int
    batch_size: int

    # Timing
    start_time: float
    end_time: Optional[float] = None
    execution_duration_ms: Optional[float] = None

    # Dependencies
    depends_on_index: Optional[int] = None
    parallel_peer_ids: List[str] = field(default_factory=list)

    # Results
    success: bool = False
    has_real_data: bool = False
    error: Optional[str] = None

    def complete(self, success: bool, has_real_data: bool, error: Optional[str] = None):
        """Mark task as completed"""
        self.end_time = time.time()
        self.execution_duration_ms = (self.end_time - self.start_time) * 1000
        self.success = success
        self.has_real_data = has_real_data
        self.error = error

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)


@dataclass
class BatchExecution:
    """Record of a parallel batch execution"""
    batch_id: int
    batch_size: int
    task_ids: List[str]
    agent_names: List[str]

    # Timing
    start_time: float
    end_time: Optional[float] = None
    execution_duration_ms: Optional[float] = None

    def complete(self):
        """Mark batch as completed"""
        self.end_time = time.time()
        self.execution_duration_ms = (self.end_time - self.start_time) * 1000

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)


class TaskAttributionTracker:
    """
    Tracks task execution and parallelization for performance monitoring
    """

    def __init__(self):
        self.tasks: Dict[str, TaskExecution] = {}  # task_id -> TaskExecution
        self.batches: Dict[int, BatchExecution] = {}  # batch_id -> BatchExecution
        self.step_to_task: Dict[int, str] = {}  # step_index -> task_id

        # Statistics
        self.agent_stats: Dict[str, Dict[str, Any]] = defaultdict(lambda: {
            "total_executions": 0,
            "total_duration_ms": 0,
            "avg_duration_ms": 0,
            "success_count": 0,
            "parallel_count": 0,
            "sequential_count": 0
        })

    def start_task(
        self,
        step_index: int,
        agent_name: str,
        batch_id: int,
        batch_position: int,
        batch_size: int,
        depends_on_index: Optional[int] = None
    ) -> str:
        """
        Start tracking a task

        Args:
            step_index: Index of the step in execution plan
            agent_name: Name of the agent executing
            batch_id: ID of the batch this task belongs to
            batch_position: Position within the batch (0-indexed)
            batch_size: Total size of the batch
            depends_on_index: Index of dependent step (if any)

        Returns:
            task_id: Unique identifier for this task
        """
        task_id = f"task_{step_index}_{uuid.uuid4().hex[:8]}"

        task = TaskExecution(
            task_id=task_id,
            step_index=step_index,
            agent_name=agent_name,
            batch_id=batch_id,
            batch_position=batch_position,
            batch_size=batch_size,
            start_time=time.time(),
            depends_on_index=depends_on_index
        )

        self.tasks[task_id] = task
        self.step_to_task[step_index] = task_id

        return task_id

    def complete_task(
        self,
        task_id: str,
        success: bool,
        has_real_data: bool,
        error: Optional[str] = None
    ):
        """
        Mark task as completed

        Args:
            task_id: ID of the task
            success: Whether task succeeded
            has_real_data: Whether task returned real data
            error: Error message if failed
        """
        if task_id not in self.tasks:
            return

        task = self.tasks[task_id]
        task.complete(success, has_real_data, error)

        # Update agent statistics
        stats = self.agent_stats[task.agent_name]
        stats["total_executions"] += 1
        if task.execution_duration_ms:
            stats["total_duration_ms"] += task.execution_duration_ms
            stats["avg_duration_ms"] = stats["total_duration_ms"] / stats["total_executions"]
        if success:
            stats["success_count"] += 1
        if task.batch_size > 1:
            stats["parallel_count"] += 1
        else:
            stats["sequential_count"] += 1

    def start_batch(
        self,
        batch_id: int,
        task_ids: List[str],
        agent_names: List[str]
    ):
        """
        Start tracking a batch

        Args:
            batch_id: ID of the batch
            task_ids: List of task IDs in this batch
            agent_names: List of agent names in this batch
        """
        batch = BatchExecution(
            batch_id=batch_id,
            batch_size=len(task_ids),
            task_ids=task_ids,
            agent_names=agent_names,
            start_time=time.time()
        )

        self.batches[batch_id] = batch

        # Link parallel peers
        if len(task_ids) > 1:
            for task_id in task_ids:
                if task_id in self.tasks:
                    self.tasks[task_id].parallel_peer_ids = [
                        tid for tid in task_ids if tid != task_id
                    ]

    def complete_batch(self, batch_id: int):
        """
        Mark batch as completed

        Args:
            batch_id: ID of the batch
        """
        if batch_id in self.batches:
            self.batches[batch_id].complete()

    def get_task_metadata(self, task_id: str) -> Dict[str, Any]:
        """
        Get metadata for a task (for AgentResult.metadata)

        Args:
            task_id: ID of the task

        Returns:
            Dictionary of task attribution metadata
        """
        if task_id not in self.tasks:
            return {}

        task = self.tasks[task_id]
        return {
            "task_id": task.task_id,
            "batch_id": task.batch_id,
            "batch_position": task.batch_position,
            "batch_size": task.batch_size,
            "execution_duration_ms": task.execution_duration_ms,
            "parallel_execution": task.batch_size > 1,
            "parallel_peer_count": len(task.parallel_peer_ids),
            "depends_on_step": task.depends_on_index
        }

    def get_execution_summary(self) -> Dict[str, Any]:
        """
        Get comprehensive execution summary

        Returns:
            Dictionary with execution statistics and metrics
        """
        total_tasks = len(self.tasks)
        completed_tasks = sum(1 for t in self.tasks.values() if t.end_time is not None)
        successful_tasks = sum(1 for t in self.tasks.values() if t.success)

        total_batches = len(self.batches)
        parallel_batches = sum(1 for b in self.batches.values() if b.batch_size > 1)

        # Calculate total execution time (sum of batch durations)
        total_execution_time_ms = sum(
            b.execution_duration_ms for b in self.batches.values()
            if b.execution_duration_ms is not None
        )

        # Calculate time saved by parallelization
        sequential_time_ms = sum(
            t.execution_duration_ms for t in self.tasks.values()
            if t.execution_duration_ms is not None
        )
        time_saved_ms = sequential_time_ms - total_execution_time_ms
        speedup_factor = sequential_time_ms / total_execution_time_ms if total_execution_time_ms > 0 else 1.0

        return {
            "total_tasks": total_tasks,
            "completed_tasks": completed_tasks,
            "successful_tasks": successful_tasks,
            "total_batches": total_batches,
            "parallel_batches": parallel_batches,
            "sequential_batches": total_batches - parallel_batches,
            "total_execution_time_ms": round(total_execution_time_ms, 2),
            "sequential_time_ms": round(sequential_time_ms, 2),
            "time_saved_ms": round(time_saved_ms, 2),
            "speedup_factor": round(speedup_factor, 2),
            "parallelization_efficiency": round((time_saved_ms / sequential_time_ms * 100) if sequential_time_ms > 0 else 0, 1),
            "agent_statistics": dict(self.agent_stats)
        }

    def get_task_timeline(self) -> List[Dict[str, Any]]:
        """
        Get timeline of task executions (for visualization)

        Returns:
            List of task execution records sorted by start time
        """
        timeline = []
        for task in sorted(self.tasks.values(), key=lambda t: t.start_time):
            timeline.append({
                "task_id": task.task_id,
                "agent_name": task.agent_name,
                "batch_id": task.batch_id,
                "start_time": task.start_time,
                "end_time": task.end_time,
                "duration_ms": task.execution_duration_ms,
                "parallel": task.batch_size > 1
            })
        return timeline

    def reset(self):
        """Reset all tracking data"""
        self.tasks.clear()
        self.batches.clear()
        self.step_to_task.clear()
        self.agent_stats.clear()
