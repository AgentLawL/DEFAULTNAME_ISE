"""
Test Multi-Step Workflow Service
Run: python test_workflow.py
"""
from app.services.workflow_service import WorkflowService
from app.services.external_api_service import ExternalAPIService
from app.services.rag_service import RAGService

def test_workflow():
    """Test multi-step workflow execution"""
    print("=" * 70)
    print("MULTI-STEP WORKFLOW TEST")
    print("=" * 70)

    # Initialize services
    print("\n1. Initializing services...")
    api_service = ExternalAPIService()
    rag_service = RAGService()
    workflow = WorkflowService(api_service, rag_service)

    # Test queries
    test_queries = [
        # Comparison query (multi-step)
        "Compare NVIDIA and AMD stock prices",

        # Sequential query
        "What's the weather in Tokyo and also show me NVIDIA stock price",

        # Simple query (should not trigger workflow)
        "What is quantum computing?"
    ]

    for i, query in enumerate(test_queries, 1):
        print(f"\n{'='*70}")
        print(f"Test {i}: {query}")
        print("=" * 70)

        result = workflow.execute_workflow(query)

        if result["is_workflow"]:
            print(f"\n✓ Multi-step workflow detected")
            print(f"  Tasks identified: {len(result['tasks'])}")

            for j, task in enumerate(result['tasks'], 1):
                print(f"\n  Task {j}:")
                print(f"    Type: {task.get('task_type', 'unknown')}")
                print(f"    Query: {task.get('query', 'N/A')}")
                if 'entity' in task:
                    print(f"    Entity: {task['entity']}")

            print(f"\n  Execution Results:")
            for j, task_result in enumerate(result['task_results'], 1):
                task = task_result['task']
                status = task_result['status']
                print(f"    Task {j} ({task.get('task_type')}): {status}")

                if status == "success" and task_result.get('result'):
                    data = task_result['result']
                    if isinstance(data, list) and len(data) > 0:
                        first = data[0]
                        if 'price' in first:
                            print(f"      → {first.get('symbol')}: ${first.get('price')}")
                        elif 'temperature' in first:
                            print(f"      → {first.get('city')}: {first.get('temperature')}°C")

            print(f"\n  Synthesis:")
            synthesis = result.get('synthesis', 'No synthesis available')
            print(f"    {synthesis[:200]}...")

            print(f"\n  Execution time: {result['execution_time']}s")

        else:
            print(f"\n✗ Simple query (no workflow needed)")
            print(f"  Message: {result['message']}")

    print("\n" + "=" * 70)
    print("Workflow test complete!")
    print("=" * 70)

if __name__ == "__main__":
    test_workflow()
