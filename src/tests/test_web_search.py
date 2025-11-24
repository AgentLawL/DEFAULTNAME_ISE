"""
Test Web Search Integration
Run: python test_web_search.py
"""
from app.services.web_search import WebSearch

def test_web_search():
    """Test web search with various queries"""
    print("=" * 70)
    print("WEB SEARCH TEST")
    print("=" * 70)

    search = WebSearch()

    test_queries = [
        "quantum computing explained",
        "Nobel Prize 2024 winners",
        "machine learning basics",
        "Python programming tutorial"
    ]

    for query in test_queries:
        print(f"\nQuery: {query}")
        print("-" * 70)

        results = search.search(query, max_results=3)

        for i, result in enumerate(results, 1):
            print(f"\n  Result {i}:")
            print(f"  Title: {result.get('title', 'N/A')}")
            print(f"  Snippet: {result.get('snippet', 'N/A')[:120]}...")
            print(f"  URL: {result.get('url', 'N/A')}")
            print(f"  Source: {result.get('source', 'N/A')}")

    print("\n" + "=" * 70)
    print("Web search test complete!")
    print("=" * 70)

if __name__ == "__main__":
    test_web_search()
