"""
Test script for Finance API - Stock quotes and comparisons
"""
import requests
import json

BASE_URL = "http://localhost:8000"

def test_single_stock():
    """Test single stock query"""
    print("=" * 60)
    print("Test 1: Single Stock Query - 'What is NVIDIA stock price?'")
    print("=" * 60)

    response = requests.post(
        f"{BASE_URL}/search",
        json={"query": "What is NVIDIA stock price?", "max_results": 5}
    )

    if response.status_code == 200:
        data = response.json()
        print(f"\nQuery: {data['query']}")
        print(f"Source: {data['source']}")
        print(f"Search Time: {data['search_time']}s")
        print(f"\nNumber of results: {len(data['results'])}")

        print("\n" + "-" * 60)
        print("Finance Results:")
        print("-" * 60)
        for result in data['results']:
            print(f"Symbol: {result.get('symbol', 'N/A')}")
            print(f"Price: ${result.get('price', 'N/A')}")
            print(f"Change: {result.get('change', 'N/A')}")
            print(f"Change %: {result.get('change_percent', 'N/A')}")
            print(f"Volume: {result.get('volume', 'N/A')}")
            print(f"Latest Trading Day: {result.get('latest_trading_day', 'N/A')}")
            print(f"Source: {result.get('source', 'N/A')}")

        print("\n" + "-" * 60)
        print("LLM Answer:")
        print("-" * 60)
        print(data['answer'])

        # Check if it's using real data (not mock)
        if data['results'] and data['results'][0].get('source') == 'alpha_vantage':
            print("\n✅ Using real Alpha Vantage API (no mock data)")
            return True
        else:
            print(f"\n❌ ERROR: Expected 'alpha_vantage' source but got '{data['results'][0].get('source')}'")
            return False
    else:
        print(f"Error: {response.status_code}")
        print(response.text)
        return False

def test_stock_comparison():
    """Test stock comparison query"""
    print("\n\n" + "=" * 60)
    print("Test 2: Stock Comparison - 'Compare NVIDIA and AMD stock prices'")
    print("=" * 60)

    response = requests.post(
        f"{BASE_URL}/search",
        json={"query": "Compare NVIDIA and AMD stock prices", "max_results": 5}
    )

    if response.status_code == 200:
        data = response.json()
        print(f"\nQuery: {data['query']}")
        print(f"Source: {data['source']}")
        print(f"Search Time: {data['search_time']}s")
        print(f"\nNumber of results: {len(data['results'])}")

        print("\n" + "-" * 60)
        print("Finance Comparison Results:")
        print("-" * 60)
        for idx, result in enumerate(data['results'], 1):
            print(f"\n[{idx}] {result.get('symbol', 'N/A')}")
            print(f"    Price: ${result.get('price', 'N/A')}")
            print(f"    Change: {result.get('change', 'N/A')} ({result.get('change_percent', 'N/A')})")
            print(f"    Volume: {result.get('volume', 'N/A')}")
            print(f"    Latest Trading Day: {result.get('latest_trading_day', 'N/A')}")
            print(f"    Source: {result.get('source', 'N/A')}")

        print("\n" + "-" * 60)
        print("LLM Answer:")
        print("-" * 60)
        print(data['answer'])

        # Check if comparison returned multiple stocks
        if len(data['results']) >= 2:
            nvda_found = any(r.get('symbol') == 'NVDA' for r in data['results'])
            amd_found = any(r.get('symbol') == 'AMD' for r in data['results'])
            real_data = all(r.get('source') == 'alpha_vantage' for r in data['results'])

            if nvda_found and amd_found and real_data:
                print("\n✅ Stock comparison working correctly with real Alpha Vantage data")
                return True
            else:
                print(f"\n❌ ERROR: Comparison incomplete - NVDA:{nvda_found}, AMD:{amd_found}, Real data:{real_data}")
                return False
        else:
            print(f"\n❌ ERROR: Expected 2 or more stocks but got {len(data['results'])}")
            return False
    else:
        print(f"Error: {response.status_code}")
        print(response.text)
        return False

def test_stock_comparison_vs():
    """Test stock comparison with 'vs' keyword"""
    print("\n\n" + "=" * 60)
    print("Test 3: Stock Comparison - 'NVDA vs AMD'")
    print("=" * 60)

    response = requests.post(
        f"{BASE_URL}/search",
        json={"query": "NVDA vs AMD", "max_results": 5}
    )

    if response.status_code == 200:
        data = response.json()
        print(f"\nQuery: {data['query']}")
        print(f"Source: {data['source']}")
        print(f"Number of results: {len(data['results'])}")

        print("\n" + "-" * 60)
        print("Comparison Results:")
        print("-" * 60)
        for idx, result in enumerate(data['results'], 1):
            print(f"\n[{idx}] {result.get('symbol', 'N/A')}: ${result.get('price', 'N/A')} ({result.get('change_percent', 'N/A')})")

        print("\n" + "-" * 60)
        print("LLM Answer:")
        print("-" * 60)
        print(data['answer'])

        # Check if comparison returned multiple stocks
        if len(data['results']) >= 2:
            print("\n✅ 'vs' keyword comparison working")
            return True
        else:
            print(f"\n❌ ERROR: Expected 2 stocks but got {len(data['results'])}")
            return False
    else:
        print(f"Error: {response.status_code}")
        print(response.text)
        return False

if __name__ == "__main__":
    print("Testing Finance API (Alpha Vantage Integration)\n")

    # Test 1: Single stock
    success1 = test_single_stock()

    # Test 2: Stock comparison
    success2 = test_stock_comparison()

    # Test 3: Stock comparison with 'vs'
    success3 = test_stock_comparison_vs()

    print("\n\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    print(f"Test 1 (Single stock): {'✅ PASSED' if success1 else '❌ FAILED'}")
    print(f"Test 2 (Comparison 'compare'): {'✅ PASSED' if success2 else '❌ FAILED'}")
    print(f"Test 3 (Comparison 'vs'): {'✅ PASSED' if success3 else '❌ FAILED'}")

    if success1 and success2 and success3:
        print("\n🎉 All finance tests passed!")
        print("✅ No mock data - using real Alpha Vantage API")
        print("✅ Stock comparisons working correctly")
    else:
        print("\n⚠️ Some tests failed. Check the output above for details.")
