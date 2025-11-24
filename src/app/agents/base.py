"""
Base Agent Infrastructure and Data Models

CRITICAL RULES:
- NO mock data - all data must come from real API calls
- ALL errors must be properly propagated and displayed
- NO suppression of errors or exceptions
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
import traceback
import json


@dataclass
class AgentResult:
    """
    Standard result format for all agents

    CRITICAL: has_real_data must be True, and data must be from actual API calls
    NO mock data or fabricated information allowed
    """
    agent_name: str
    success: bool
    data: Any
    has_real_data: bool  # MUST be True for valid results
    error: Optional[str] = None
    error_traceback: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    def __post_init__(self):
        """Validate result"""
        if self.success and not self.has_real_data:
            raise ValueError(
                f"Agent '{self.agent_name}' marked as success but has_real_data=False. "
                "This indicates mock/fabricated data which is not allowed."
            )

        if self.has_real_data and self.data is None:
            raise ValueError(
                f"Agent '{self.agent_name}' has_real_data=True but data is None"
            )

    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization"""
        return {
            'agent_name': self.agent_name,
            'success': self.success,
            'data': self.data,
            'has_real_data': self.has_real_data,
            'error': self.error,
            'error_traceback': self.error_traceback,
            'metadata': self.metadata,
            'timestamp': self.timestamp
        }


@dataclass
class AgentError:
    """
    Standard error format for all agents

    CRITICAL: All errors must be displayed to user, not suppressed
    """
    agent_name: str
    error_type: str
    message: str
    traceback: str
    display_to_user: bool = True  # Always display errors
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> Dict:
        """Convert to dictionary for display"""
        return {
            'agent_name': self.agent_name,
            'error_type': self.error_type,
            'message': self.message,
            'traceback': self.traceback,
            'display_to_user': self.display_to_user,
            'timestamp': self.timestamp
        }

    def format_for_ui(self) -> str:
        """Format error message for UI display"""
        return f"""
❌ Error in {self.agent_name}

Type: {self.error_type}
Message: {self.message}

Technical Details:
{self.traceback}

Time: {self.timestamp}
"""


class AgentBase(ABC):
    """
    Base class for all agents

    All agents must:
    1. Return real data from actual API calls (NO mock data)
    2. Properly handle and propagate errors
    3. Validate input before execution
    4. Track execution history
    """

    def __init__(self):
        self.execution_history: List[AgentResult] = []
        self.version = "1.0.0"

    @property
    @abstractmethod
    def agent_name(self) -> str:
        """Agent name identifier"""
        pass

    @property
    @abstractmethod
    def agent_type(self) -> str:
        """Agent type: 'tool', 'coordinator', 'processor'"""
        pass

    @property
    @abstractmethod
    def capabilities(self) -> List[str]:
        """List of capabilities this agent provides"""
        pass

    @abstractmethod
    async def execute(self, input_data: Dict[str, Any]) -> AgentResult:
        """
        Execute agent's primary function

        CRITICAL:
        - Must return real data from actual API calls
        - NO mock data or fabricated information
        - All errors must be caught and returned as AgentResult with error info
        - has_real_data must be True if data is returned

        Args:
            input_data: Input parameters for execution

        Returns:
            AgentResult with real data or error information
        """
        pass

    def validate_input(self, input_data: Dict[str, Any]) -> bool:
        """
        Validate input before execution

        Args:
            input_data: Input to validate

        Returns:
            True if valid, raises ValueError if invalid
        """
        if not isinstance(input_data, dict):
            raise ValueError(f"Input must be dictionary, got {type(input_data)}")
        return True

    def handle_error(self, error: Exception, input_data: Dict[str, Any]) -> AgentResult:
        """
        Convert errors to AgentResult format

        CRITICAL: All errors are returned with display_to_user=True
        NO error suppression allowed

        Args:
            error: The exception that occurred
            input_data: The input that caused the error

        Returns:
            AgentResult with error information
        """
        error_info = AgentError(
            agent_name=self.agent_name,
            error_type=type(error).__name__,
            message=str(error),
            traceback=traceback.format_exc(),
            display_to_user=True
        )

        result = AgentResult(
            agent_name=self.agent_name,
            success=False,
            data=None,
            has_real_data=False,
            error=error_info.message,
            error_traceback=error_info.traceback,
            metadata={'input': input_data}
        )

        # Log to history
        self.execution_history.append(result)

        return result

    def verify_real_data(self, data: Any) -> bool:
        """
        Verify that data is real, not mock/fabricated

        Args:
            data: Data to verify

        Returns:
            True if data appears real, False if mock/fabricated
        """
        if data is None:
            return False

        # Check for common mock data indicators
        mock_indicators = [
            'test', 'mock', 'example', 'sample', 'demo',
            'fake', 'placeholder', 'dummy', 'lorem ipsum'
        ]

        data_str = json.dumps(data).lower() if not isinstance(data, str) else data.lower()

        # If any mock indicator is found, this is likely mock data
        if any(indicator in data_str for indicator in mock_indicators):
            return False

        return True

    def get_execution_summary(self) -> Dict[str, Any]:
        """
        Get summary of execution history

        Returns:
            Summary statistics
        """
        total_executions = len(self.execution_history)
        successful = sum(1 for r in self.execution_history if r.success)
        failed = total_executions - successful

        return {
            'agent_name': self.agent_name,
            'total_executions': total_executions,
            'successful': successful,
            'failed': failed,
            'success_rate': successful / total_executions if total_executions > 0 else 0,
            'last_execution': self.execution_history[-1].timestamp if self.execution_history else None
        }


@dataclass
class QueryAnalysis:
    """Result of query analysis by PlanningAgent"""
    intent: str  # primary, compare, navigate, search, etc.
    sub_queries: List[str]
    tools_required: List[Dict[str, Any]]
    processing_steps: List[str]
    output_format: str
    confidence: float = 1.0


@dataclass
class ExecutionPlan:
    """Execution plan created by PlanningAgent"""
    query: str
    analysis: QueryAnalysis
    steps: List[Dict[str, Any]]
    expected_agents: List[str]
    estimated_duration: Optional[float] = None


@dataclass
class FinalResponse:
    """Final synthesized response"""
    query: str
    answer: str
    sources: List[Dict[str, Any]]
    has_data: bool
    agent_execution_summary: Dict[str, Any]
    error: Optional[str] = None
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON response"""
        return {
            'query': self.query,
            'answer': self.answer,
            'sources': self.sources,
            'has_data': self.has_data,
            'agent_execution_summary': self.agent_execution_summary,
            'error': self.error,
            'timestamp': self.timestamp
        }
