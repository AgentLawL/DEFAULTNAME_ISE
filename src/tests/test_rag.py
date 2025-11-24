"""
Test RAG Pipeline - Document ingestion and retrieval
Run: python test_rag.py
"""
from app.services.rag_service import RAGService
from pathlib import Path

def create_test_documents():
    """Create sample test documents"""
    test_dir = Path("data/test_docs")
    test_dir.mkdir(parents=True, exist_ok=True)

    # Create sample TXT files
    docs = {
        "nvidia_earnings.txt": """
NVIDIA Q3 2024 Earnings Report

NVIDIA Corporation reported record revenue of $18.12 billion for Q3 2024,
up 206% year-over-year. Data Center revenue reached $14.51 billion,
driven by strong demand for AI computing platforms.

The company's Hopper architecture GPUs continue to see exceptional demand
from cloud providers and enterprises deploying generative AI applications.
CEO Jensen Huang stated that AI is transforming every industry.
        """,

        "company_policy.txt": """
Employee Remote Work Policy - Updated 2024

All employees are eligible for hybrid work arrangements with minimum
2 days per week in office. Remote work requests must be approved by
direct managers.

Equipment: Company will provide laptop, monitor, and ergonomic chair
for home office setup. Internet reimbursement up to $50/month.

Working hours: Core hours 10AM-3PM local time. Flexible schedule outside
core hours with manager approval.
        """,

        "python_guide.txt": """
Python Best Practices Guide

1. Use type hints for function parameters and return values
2. Follow PEP 8 style guidelines for consistent formatting
3. Write docstrings for all public functions and classes
4. Use list comprehensions for simple transformations
5. Prefer f-strings for string formatting
6. Handle exceptions explicitly - avoid bare except clauses
7. Use context managers (with statement) for resource management
        """
    }

    for filename, content in docs.items():
        file_path = test_dir / filename
        with open(file_path, "w") as f:
            f.write(content.strip())

    return test_dir

def test_rag_pipeline():
    print("=" * 70)
    print("RAG PIPELINE TEST")
    print("=" * 70)

    # Initialize RAG service
    print("\n1. Initializing RAG service...")
    rag = RAGService()

    # Clear existing data
    print("\n2. Clearing existing documents...")
    rag.clear_all()

    # Create test documents
    print("\n3. Creating test documents...")
    test_dir = create_test_documents()

    # Ingest documents
    print("\n4. Ingesting documents...")
    for doc_file in test_dir.glob("*.txt"):
        chunks = rag.ingest_document(str(doc_file))
        print(f"   ✓ {doc_file.name}: {chunks} chunks")

    # Show stats
    print("\n5. RAG Statistics:")
    stats = rag.get_stats()
    for key, value in stats.items():
        print(f"   {key}: {value}")

    # Test queries
    print("\n6. Testing Search Queries:")
    print("-" * 70)

    test_queries = [
        "What was NVIDIA's Q3 revenue?",
        "What is the remote work policy?",
        "How should I format strings in Python?",
    ]

    for query in test_queries:
        print(f"\nQuery: {query}")
        results = rag.search(query, top_k=2, use_reranking=True)

        for i, result in enumerate(results, 1):
            print(f"\n  Result {i}:")
            print(f"  Source: {result['metadata']['source_file']}")
            print(f"  Rerank Score: {result['rerank_score']:.4f}")
            print(f"  Text Preview: {result['text'][:150]}...")

    print("\n" + "=" * 70)
    print("Test complete!")
    print("=" * 70)

if __name__ == "__main__":
    test_rag_pipeline()
