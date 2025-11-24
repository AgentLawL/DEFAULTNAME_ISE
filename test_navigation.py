"""
Test script for Navigation integration
"""
import requests
import json

BASE_URL = "http://localhost:8000"

def test_navigation_query_1():
    """Test navigation query: 'how to travel from Kowloon to HKUST'"""
    print("=" * 60)
    print("Testing Navigation Query: 'how to travel from Kowloon to HKUST'")
    print("=" * 60)

    response = requests.post(
        f"{BASE_URL}/search",
        json={"query": "how to travel from Kowloon to HKUST", "max_results": 5}
    )

    if response.status_code == 200:
        data = response.json()
        print(f"\nQuery: {data['query']}")
        print(f"Source: {data['source']}")
        print(f"API Category: Should be 'navigation'")
        print(f"Search Time: {data['search_time']}s")
        print(f"\nNumber of results: {len(data['results'])}")

        print("\n" + "-" * 60)
        print("Navigation Results:")
        print("-" * 60)
        if data['results'] and len(data['results']) > 0:
            result = data['results'][0]
            print(f"Type: {result.get('type', 'N/A')}")
            print(f"From: {result.get('start_location', 'N/A')}")
            print(f"To: {result.get('end_location', 'N/A')}")
            print(f"Mode: {result.get('mode', 'N/A')}")
            print(f"Distance: {result.get('distance_km', 'N/A')} km ({result.get('distance_miles', 'N/A')} miles)")
            print(f"Duration: {result.get('duration_minutes', 'N/A')} minutes ({result.get('duration_hours', 'N/A')} hours)")

            directions = result.get('directions', [])
            if directions:
                print(f"\nDirections ({len(directions)} steps):")
                for idx, step in enumerate(directions[:5], 1):  # Show first 5
                    print(f"  {idx}. {step.get('instruction', 'N/A')}")

        print("\n" + "-" * 60)
        print("LLM Answer:")
        print("-" * 60)
        print(data['answer'])

        # Check if it's navigation
        if data['source'] == 'api' and data['results'][0].get('type') == 'navigation':
            return True
        else:
            print(f"\n❌ ERROR: Expected 'navigation' but got source='{data['source']}', type='{data['results'][0].get('type')}'")
            return False
    else:
        print(f"Error: {response.status_code}")
        print(response.text)
        return False

def test_navigation_query_2():
    """Test navigation query: 'Provide the route from Kennedy Town to Hong Kong International Airport'"""
    print("\n\n" + "=" * 60)
    print("Testing Navigation Query: 'Provide the route from Kennedy Town to Hong Kong International Airport'")
    print("=" * 60)

    response = requests.post(
        f"{BASE_URL}/search",
        json={"query": "Provide the route from Kennedy Town to Hong Kong International Airport", "max_results": 5}
    )

    if response.status_code == 200:
        data = response.json()
        print(f"\nQuery: {data['query']}")
        print(f"Source: {data['source']}")
        print(f"API Category: Should be 'navigation'")
        print(f"Search Time: {data['search_time']}s")
        print(f"\nNumber of results: {len(data['results'])}")

        print("\n" + "-" * 60)
        print("Navigation Results:")
        print("-" * 60)
        if data['results'] and len(data['results']) > 0:
            result = data['results'][0]
            print(f"Type: {result.get('type', 'N/A')}")
            print(f"From: {result.get('start_location', 'N/A')}")
            print(f"To: {result.get('end_location', 'N/A')}")
            print(f"Mode: {result.get('mode', 'N/A')}")
            print(f"Distance: {result.get('distance_km', 'N/A')} km ({result.get('distance_miles', 'N/A')} miles)")
            print(f"Duration: {result.get('duration_minutes', 'N/A')} minutes ({result.get('duration_hours', 'N/A')} hours)")

        print("\n" + "-" * 60)
        print("LLM Answer:")
        print("-" * 60)
        print(data['answer'])

        # Check if it's navigation
        if data['source'] == 'api' and data['results'][0].get('type') == 'navigation':
            return True
        else:
            print(f"\n❌ ERROR: Expected 'navigation' but got source='{data['source']}', type='{data['results'][0].get('type')}'")
            return False
    else:
        print(f"Error: {response.status_code}")
        print(response.text)
        return False

if __name__ == "__main__":
    print("Testing Navigation Function Activation\n")

    # Test 1: "how to travel from X to Y"
    success1 = test_navigation_query_1()

    # Test 2: "Provide the route from X to Y"
    success2 = test_navigation_query_2()

    print("\n\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    print(f"Test 1 (how to travel): {'✅ PASSED' if success1 else '❌ FAILED'}")
    print(f"Test 2 (provide the route): {'✅ PASSED' if success2 else '❌ FAILED'}")

    if success1 and success2:
        print("\n🎉 All navigation tests passed! Navigation function is correctly activated.")
    else:
        print("\n⚠️ Some tests failed. The queries may not be routing to the navigation function.")
