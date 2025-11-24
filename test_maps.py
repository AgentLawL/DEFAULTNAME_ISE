"""
Test script for Google Maps integration
"""
import requests
import json

BASE_URL = "http://localhost:8000"

def test_maps_query():
    """Test Google Maps place search"""
    print("=" * 60)
    print("Testing Maps Query: 'Find coffee shops in New York'")
    print("=" * 60)

    response = requests.post(
        f"{BASE_URL}/search",
        json={"query": "Find coffee shops in New York", "max_results": 5}
    )

    if response.status_code == 200:
        data = response.json()
        print(f"\nQuery: {data['query']}")
        print(f"Source: {data['source']}")
        print(f"Search Time: {data['search_time']}s")
        print(f"\nNumber of results: {len(data['results'])}")

        print("\n" + "-" * 60)
        print("Results:")
        print("-" * 60)
        for idx, result in enumerate(data['results'][:3], 1):  # Show first 3
            print(f"\n[{idx}] {result.get('title', 'N/A')}")
            print(f"    Type: {result.get('type', 'N/A')}")
            print(f"    Address: {result.get('address', 'N/A')}")
            print(f"    Rating: {result.get('rating', 'N/A')} ({result.get('reviews', 0)} reviews)")
            print(f"    Phone: {result.get('phone', 'N/A')}")

        print("\n" + "-" * 60)
        print("LLM Answer:")
        print("-" * 60)
        print(data['answer'])

        return True
    else:
        print(f"Error: {response.status_code}")
        print(response.text)
        return False

def test_maps_query_2():
    """Test another maps query"""
    print("\n\n" + "=" * 60)
    print("Testing Maps Query: 'Best restaurants near Times Square'")
    print("=" * 60)

    response = requests.post(
        f"{BASE_URL}/search",
        json={"query": "Best restaurants near Times Square", "max_results": 5}
    )

    if response.status_code == 200:
        data = response.json()
        print(f"\nQuery: {data['query']}")
        print(f"Source: {data['source']}")
        print(f"Search Time: {data['search_time']}s")
        print(f"\nNumber of results: {len(data['results'])}")

        print("\n" + "-" * 60)
        print("Results:")
        print("-" * 60)
        for idx, result in enumerate(data['results'][:3], 1):
            print(f"\n[{idx}] {result.get('title', 'N/A')}")
            print(f"    Type: {result.get('type', 'N/A')}")
            print(f"    Address: {result.get('address', 'N/A')}")
            print(f"    Rating: {result.get('rating', 'N/A')}")

        print("\n" + "-" * 60)
        print("LLM Answer:")
        print("-" * 60)
        print(data['answer'])

        return True
    else:
        print(f"Error: {response.status_code}")
        print(response.text)
        return False

if __name__ == "__main__":
    print("Testing Google Maps Integration\n")

    # Test 1: Coffee shops
    success1 = test_maps_query()

    # Test 2: Restaurants
    success2 = test_maps_query_2()

    print("\n\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    print(f"Test 1 (Coffee shops): {'✅ PASSED' if success1 else '❌ FAILED'}")
    print(f"Test 2 (Restaurants): {'✅ PASSED' if success2 else '❌ FAILED'}")

    if success1 and success2:
        print("\n🎉 All tests passed! Maps integration is working correctly.")
    else:
        print("\n⚠️ Some tests failed. Check the output above for details.")
