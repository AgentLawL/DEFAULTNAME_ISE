"""
Test script for Source Selection logic
Run: python test_source_selection.py
"""
from app.services.source_selector import SourceSelector

def test_queries():
    selector = SourceSelector()

    test_cases = [
        # RAG queries (private documents)
        "What's in my uploaded company policy document?",
        "Search our internal sales reports",

        # API - Weather
        "What's the weather in Beijing today?",
        "Will it rain in Shanghai tomorrow?",

        # API - Finance
        "What's NVIDIA's current stock price?",
        "Show me Tesla's latest earnings report",

        # API - Transportation
        "Are there any flight delays from SFO to LAX?",
        "Train schedule from Boston to NYC",

        # Web search (general knowledge)
        "Who won the 2024 Nobel Prize in Physics?",
        "Explain quantum computing",
    ]

    print("=" * 70)
    print("SOURCE SELECTION TEST")
    print("=" * 70)

    for query in test_cases:
        print(f"\nQuery: {query}")
        source, category = selector.select_source(query)
        print(f"→ Source: {source.upper()}", end="")
        if category != "none":
            print(f" | Category: {category}")
        else:
            print()

    print("\n" + "=" * 70)
    print("Test complete!")

if __name__ == "__main__":
    test_queries()
