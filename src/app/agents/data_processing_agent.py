"""
Data Processing Agent - Analysis, Comparison, and Ranking

Handles data manipulation, comparison, ranking, filtering, and aggregation.
This agent processes results from other agents (SearchAgent, NavigationAgent, etc.)
to extract insights and perform structured analysis.

CRITICAL: NO mock data - all processing on real data from other agents
"""
from typing import Dict, Any, List, Optional, Callable
from .base import AgentBase, AgentResult
import statistics


class DataProcessingAgent(AgentBase):
    """
    Data processing and analysis agent

    Capabilities:
    - Compare items based on criteria
    - Rank items by score/rating/value
    - Filter items based on conditions
    - Aggregate data (sum, avg, min, max, etc.)
    - Extract specific fields from data
    - Sort and deduplicate results

    CRITICAL: NO mock data - only processes real data from other agents
    """

    def __init__(self):
        super().__init__()

    @property
    def agent_name(self) -> str:
        return "DataProcessingAgent"

    @property
    def agent_type(self) -> str:
        return "processor"

    @property
    def capabilities(self) -> List[str]:
        return [
            "compare",
            "rank",
            "filter",
            "aggregate",
            "sort",
            "extract",
            "deduplicate"
        ]

    async def execute(self, input_data: Dict[str, Any]) -> AgentResult:
        """
        Execute data processing operation

        Args:
            input_data: {
                "operation": "compare"|"rank"|"filter"|"aggregate"|"sort"|"extract",
                "data": List[Dict] or Dict - data to process,
                "criteria": str or List[str] - field(s) to use for operation,
                "condition": Optional[Dict] - for filter operation,
                "order": "asc"|"desc" - for rank/sort operations,
                "top_n": Optional[int] - limit results to top N,
                "aggregation_func": "sum"|"avg"|"min"|"max"|"count" - for aggregate
            }

        Returns:
            AgentResult with processed data
        """
        try:
            self.validate_input(input_data)

            operation = input_data["operation"]
            data = input_data["data"]

            print(f"📊 DataProcessingAgent executing: {operation}")

            # Ensure data is a list
            if isinstance(data, dict):
                data = [data]

            # Verify input data is real
            if not self.verify_real_data(data):
                return AgentResult(
                    agent_name=self.agent_name,
                    success=False,
                    data=[],
                    has_real_data=False,
                    error="Input data contains mock/test data - cannot process",
                    metadata={"operation": operation}
                )

            # Route to appropriate handler
            if operation == "compare":
                result_data = self._compare_items(data, input_data.get("criteria"))
            elif operation == "rank":
                result_data = self._rank_items(
                    data,
                    input_data.get("criteria"),
                    input_data.get("order", "desc"),
                    input_data.get("top_n")
                )
            elif operation == "filter":
                result_data = self._filter_items(data, input_data.get("condition"))
            elif operation == "aggregate":
                result_data = self._aggregate_data(
                    data,
                    input_data.get("criteria"),
                    input_data.get("aggregation_func", "sum")
                )
            elif operation == "sort":
                result_data = self._sort_items(
                    data,
                    input_data.get("criteria"),
                    input_data.get("order", "asc")
                )
            elif operation == "extract":
                result_data = self._extract_fields(data, input_data.get("criteria"))
            elif operation == "deduplicate":
                result_data = self._deduplicate_items(data, input_data.get("criteria"))
            else:
                return AgentResult(
                    agent_name=self.agent_name,
                    success=False,
                    data=[],
                    has_real_data=False,
                    error=f"Invalid operation: {operation}",
                    metadata={"operation": operation}
                )

            if not result_data:
                return AgentResult(
                    agent_name=self.agent_name,
                    success=False,
                    data=[],
                    has_real_data=False,
                    error=f"No results after {operation} operation",
                    metadata={"operation": operation, "input_size": len(data)}
                )

            result = AgentResult(
                agent_name=self.agent_name,
                success=True,
                data=result_data,
                has_real_data=True,
                metadata={
                    "operation": operation,
                    "input_size": len(data),
                    "output_size": len(result_data) if isinstance(result_data, list) else 1
                }
            )

            self.execution_history.append(result)
            print(f"✅ DataProcessingAgent completed: {operation}")

            return result

        except Exception as e:
            return self.handle_error(e, input_data)

    def _compare_items(self, items: List[Dict], criteria: Optional[str]) -> List[Dict]:
        """
        Compare items based on criteria

        Args:
            items: List of items to compare
            criteria: Field to compare (e.g., "price", "rating")

        Returns:
            Comparison result with differences highlighted
        """
        if not criteria:
            # Return side-by-side comparison
            return [{
                "type": "comparison",
                "items": items,
                "num_items": len(items),
                "comparison_mode": "full"
            }]

        # Extract values for criteria
        comparison_result = {
            "type": "comparison",
            "criteria": criteria,
            "items": []
        }

        for item in items:
            value = self._get_nested_value(item, criteria)
            comparison_result["items"].append({
                "item": item,
                "value": value,
                "value_type": type(value).__name__
            })

        # Add comparison stats
        values = [r["value"] for r in comparison_result["items"] if r["value"] is not None]
        if values and all(isinstance(v, (int, float)) for v in values):
            comparison_result["stats"] = {
                "min": min(values),
                "max": max(values),
                "avg": statistics.mean(values),
                "median": statistics.median(values)
            }

        return [comparison_result]

    def _rank_items(
        self,
        items: List[Dict],
        criteria: Optional[str],
        order: str = "desc",
        top_n: Optional[int] = None
    ) -> List[Dict]:
        """
        Rank items by criteria

        Args:
            items: List of items to rank
            criteria: Field to rank by (e.g., "rating", "price")
            order: "asc" or "desc"
            top_n: Optional limit to top N results

        Returns:
            Ranked list of items
        """
        if not criteria:
            # Return items as-is if no criteria
            return items[:top_n] if top_n else items

        # Sort items by criteria
        sorted_items = self._sort_items(items, criteria, order)

        # Add rank field
        ranked_items = []
        for idx, item in enumerate(sorted_items):
            item_copy = item.copy()
            item_copy["rank"] = idx + 1
            item_copy["ranked_by"] = criteria
            ranked_items.append(item_copy)

        # Apply top_n limit
        if top_n:
            ranked_items = ranked_items[:top_n]

        return ranked_items

    def _filter_items(self, items: List[Dict], condition: Optional[Dict]) -> List[Dict]:
        """
        Filter items based on condition

        Args:
            items: List of items to filter
            condition: {
                "field": str,
                "operator": "eq"|"ne"|"gt"|"gte"|"lt"|"lte"|"contains"|"in",
                "value": Any
            }

        Returns:
            Filtered list of items
        """
        if not condition:
            return items

        field = condition.get("field")
        operator = condition.get("operator", "eq")
        value = condition.get("value")

        if not field:
            return items

        filtered = []
        for item in items:
            item_value = self._get_nested_value(item, field)

            if self._check_condition(item_value, operator, value):
                filtered.append(item)

        return filtered

    def _aggregate_data(
        self,
        items: List[Dict],
        criteria: Optional[str],
        func: str = "sum"
    ) -> List[Dict]:
        """
        Aggregate data using aggregation function

        Args:
            items: List of items to aggregate
            criteria: Field to aggregate
            func: "sum"|"avg"|"min"|"max"|"count"

        Returns:
            Aggregation result
        """
        if not criteria and func != "count":
            raise ValueError("Criteria required for aggregation (except count)")

        # Extract values
        if func == "count":
            result_value = len(items)
        else:
            values = []
            for item in items:
                val = self._get_nested_value(item, criteria)
                if val is not None and isinstance(val, (int, float)):
                    values.append(val)

            if not values:
                raise ValueError(f"No numeric values found for criteria: {criteria}")

            if func == "sum":
                result_value = sum(values)
            elif func == "avg":
                result_value = statistics.mean(values)
            elif func == "min":
                result_value = min(values)
            elif func == "max":
                result_value = max(values)
            else:
                raise ValueError(f"Invalid aggregation function: {func}")

        return [{
            "type": "aggregation",
            "function": func,
            "criteria": criteria,
            "result": result_value,
            "num_items": len(items)
        }]

    def _sort_items(
        self,
        items: List[Dict],
        criteria: Optional[str],
        order: str = "asc"
    ) -> List[Dict]:
        """
        Sort items by criteria

        Args:
            items: List of items to sort
            criteria: Field to sort by
            order: "asc" or "desc"

        Returns:
            Sorted list of items
        """
        if not criteria:
            return items

        # Sort with None handling
        reverse = (order == "desc")

        try:
            sorted_items = sorted(
                items,
                key=lambda x: (
                    self._get_nested_value(x, criteria) is None,
                    self._get_nested_value(x, criteria)
                ),
                reverse=reverse
            )
            return sorted_items
        except TypeError:
            # Mixed types, sort by string representation
            sorted_items = sorted(
                items,
                key=lambda x: str(self._get_nested_value(x, criteria) or ""),
                reverse=reverse
            )
            return sorted_items

    def _extract_fields(self, items: List[Dict], fields: Optional[List[str]]) -> List[Dict]:
        """
        Extract specific fields from items

        Args:
            items: List of items
            fields: List of field names to extract

        Returns:
            Items with only specified fields
        """
        if not fields:
            return items

        # Ensure fields is a list
        if isinstance(fields, str):
            fields = [fields]

        extracted = []
        for item in items:
            extracted_item = {}
            for field in fields:
                value = self._get_nested_value(item, field)
                if value is not None:
                    extracted_item[field] = value
            if extracted_item:
                extracted.append(extracted_item)

        return extracted

    def _deduplicate_items(self, items: List[Dict], key_field: Optional[str]) -> List[Dict]:
        """
        Remove duplicate items

        Args:
            items: List of items
            key_field: Field to use for deduplication (if None, use entire dict)

        Returns:
            Deduplicated list
        """
        if not key_field:
            # Deduplicate by entire dict
            seen = set()
            deduplicated = []
            for item in items:
                item_str = str(sorted(item.items()))
                if item_str not in seen:
                    seen.add(item_str)
                    deduplicated.append(item)
            return deduplicated
        else:
            # Deduplicate by key field
            seen = set()
            deduplicated = []
            for item in items:
                key_value = self._get_nested_value(item, key_field)
                if key_value not in seen:
                    seen.add(key_value)
                    deduplicated.append(item)
            return deduplicated

    def _get_nested_value(self, item: Dict, path: str) -> Any:
        """
        Get value from nested dict using dot notation

        Args:
            item: Dictionary to search
            path: Path to value (e.g., "user.profile.name")

        Returns:
            Value at path, or None if not found
        """
        keys = path.split(".")
        value = item

        for key in keys:
            if isinstance(value, dict):
                value = value.get(key)
            else:
                return None

        return value

    def _check_condition(self, value: Any, operator: str, target: Any) -> bool:
        """
        Check if value meets condition

        Args:
            value: Value to check
            operator: Comparison operator
            target: Target value

        Returns:
            True if condition met, False otherwise
        """
        if value is None:
            return False

        if operator == "eq":
            return value == target
        elif operator == "ne":
            return value != target
        elif operator == "gt":
            return value > target
        elif operator == "gte":
            return value >= target
        elif operator == "lt":
            return value < target
        elif operator == "lte":
            return value <= target
        elif operator == "contains":
            return target in str(value)
        elif operator == "in":
            return value in target
        else:
            return False

    def validate_input(self, input_data: Dict[str, Any]) -> bool:
        """Validate data processing agent input"""
        super().validate_input(input_data)

        if "operation" not in input_data:
            raise ValueError("Input must contain 'operation' field")

        if "data" not in input_data:
            raise ValueError("Input must contain 'data' field")

        operation = input_data["operation"]
        valid_operations = ["compare", "rank", "filter", "aggregate", "sort", "extract", "deduplicate"]

        if operation not in valid_operations:
            raise ValueError(f"Invalid operation: {operation}. Must be one of {valid_operations}")

        # Validate data is list or dict
        data = input_data["data"]
        if not isinstance(data, (list, dict)):
            raise ValueError("Data must be a list or dictionary")

        # Validate operation-specific requirements
        if operation == "filter" and "condition" not in input_data:
            raise ValueError("Filter operation requires 'condition' field")

        if operation == "aggregate" and "aggregation_func" not in input_data:
            raise ValueError("Aggregate operation requires 'aggregation_func' field")

        return True
