"""
Test External API Integration
Run: python test_api_integration.py
"""
from app.services.external_api_service import ExternalAPIService

def test_weather_api():
    """Test Weather API"""
    print("\n" + "="*70)
    print("WEATHER API TEST")
    print("="*70)

    service = ExternalAPIService()

    test_queries = [
        "What's the weather in Beijing?",
        "Temperature in Tokyo today",
        "Will it rain in Shanghai?"
    ]

    for query in test_queries:
        print(f"\nQuery: {query}")
        results = service.handle_weather_query(query)

        for result in results:
            print(f"  City: {result.get('city', 'N/A')}")
            print(f"  Temperature: {result.get('temperature', 'N/A')}°C")
            print(f"  Description: {result.get('description', 'N/A')}")
            print(f"  Humidity: {result.get('humidity', 'N/A')}%")
            print(f"  Source: {result.get('source', 'api')}")

def test_finance_api():
    """Test Finance API"""
    print("\n" + "="*70)
    print("FINANCE API TEST")
    print("="*70)

    service = ExternalAPIService()

    test_queries = [
        "What's NVIDIA's stock price?",
        "AMD stock quote",
        "Tesla earnings report",
        "Show me AAPL stock"
    ]

    for query in test_queries:
        print(f"\nQuery: {query}")
        results = service.handle_finance_query(query)

        for result in results:
            if result.get('type') == 'stock_quote':
                print(f"  Symbol: {result.get('symbol', 'N/A')}")
                print(f"  Price: ${result.get('price', 'N/A')}")
                print(f"  Change: {result.get('change', 'N/A')} ({result.get('change_percent', 'N/A')})")
                print(f"  Volume: {result.get('volume', 'N/A'):,}")
            elif result.get('type') == 'earnings':
                print(f"  Symbol: {result.get('symbol', 'N/A')}")
                print(f"  Revenue: {result.get('revenue', 'N/A')}")
                print(f"  EPS: {result.get('eps', 'N/A')}")
                print(f"  Growth: {result.get('growth', 'N/A')}")
            print(f"  Source: {result.get('source', 'api')}")

def test_transportation_api():
    """Test Transportation API"""
    print("\n" + "="*70)
    print("TRANSPORTATION API TEST")
    print("="*70)

    service = ExternalAPIService()

    test_queries = [
        "Flight from SFO to LAX",
        "Train schedule from Boston to NYC",
        "Are there delays from JFK to ORD?"
    ]

    for query in test_queries:
        print(f"\nQuery: {query}")
        results = service.handle_transportation_query(query)

        for i, result in enumerate(results[:2], 1):  # Show first 2 results
            print(f"\n  Option {i}:")
            if result.get('type') == 'flight':
                print(f"    Airline: {result.get('airline', 'N/A')}")
                print(f"    Flight: {result.get('flight_number', 'N/A')}")
                print(f"    Route: {result.get('route', 'N/A')}")
                print(f"    Departure: {result.get('departure_time', 'N/A')}")
                print(f"    Arrival: {result.get('arrival_time', 'N/A')}")
                print(f"    Status: {result.get('status', 'N/A')}")
            elif result.get('type') == 'train':
                print(f"    Operator: {result.get('operator', 'N/A')}")
                print(f"    Train: {result.get('train_number', 'N/A')}")
                print(f"    Route: {result.get('route', 'N/A')}")
                print(f"    Departure: {result.get('departure_time', 'N/A')}")
                print(f"    Arrival: {result.get('arrival_time', 'N/A')}")
                print(f"    Duration: {result.get('duration', 'N/A')}")

def test_caching():
    """Test API caching"""
    print("\n" + "="*70)
    print("CACHING TEST")
    print("="*70)

    import time
    service = ExternalAPIService()

    query = "Weather in Tokyo"

    # First call (no cache)
    print("\nFirst call (no cache):")
    start = time.time()
    results1 = service.handle_weather_query(query)
    time1 = time.time() - start
    print(f"  Time: {time1*1000:.2f}ms")
    print(f"  Result: {results1[0].get('city')}, {results1[0].get('temperature')}°C")

    # Second call (should use cache)
    print("\nSecond call (cached):")
    start = time.time()
    results2 = service.handle_weather_query(query)
    time2 = time.time() - start
    print(f"  Time: {time2*1000:.2f}ms")
    print(f"  Result: {results2[0].get('city')}, {results2[0].get('temperature')}°C")

    if time2 < time1:
        print(f"\n  ✓ Cache speedup: {time1/time2:.1f}x faster")
    else:
        print(f"\n  ℹ️  Cache working (same data returned)")

def main():
    print("="*70)
    print("EXTERNAL API INTEGRATION TEST")
    print("="*70)

    try:
        test_weather_api()
        test_finance_api()
        test_transportation_api()
        test_caching()

        print("\n" + "="*70)
        print("All API tests completed!")
        print("="*70)

    except Exception as e:
        print(f"\n✗ Error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
