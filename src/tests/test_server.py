"""
Test ISE Server End-to-End
Run server first: python main.py
Then run this: python test_server.py
"""
import requests
from pathlib import Path

BASE_URL = "http://localhost:8000"

def test_health():
    """Test health endpoint"""
    print("\n1. Testing Health Check...")
    resp = requests.get(f"{BASE_URL}/health")
    print(f"   Status: {resp.status_code}")
    print(f"   Response: {resp.json()}")

def test_upload():
    """Test document upload"""
    print("\n2. Testing Document Upload...")

    # Create a test document
    test_file = Path("test_upload.txt")
    test_file.write_text("This is a test document about machine learning and neural networks.")

    try:
        with open(test_file, "rb") as f:
            files = {"file": ("test_upload.txt", f, "text/plain")}
            resp = requests.post(f"{BASE_URL}/upload", files=files)

        print(f"   Status: {resp.status_code}")
        print(f"   Response: {resp.json()}")
    finally:
        test_file.unlink()

def test_rag_status():
    """Test RAG status"""
    print("\n3. Testing RAG Status...")
    resp = requests.get(f"{BASE_URL}/rag/status")
    print(f"   Status: {resp.status_code}")
    print(f"   Response: {resp.json()}")

def test_search():
    """Test search with different query types"""
    print("\n4. Testing Search Queries...")

    queries = [
        ("What's in my uploaded document?", "Should route to RAG"),
        ("What's the weather in Tokyo?", "Should route to API (weather)"),
        ("NVIDIA stock price", "Should route to API (finance)"),
        ("Flight from SFO to LAX", "Should route to API (transportation)"),
        ("Explain quantum computing", "Should route to Web"),
    ]

    for query, expected in queries:
        print(f"\n   Query: {query}")
        print(f"   Expected: {expected}")

        resp = requests.post(
            f"{BASE_URL}/search",
            json={"query": query, "max_results": 3}
        )

        if resp.status_code == 200:
            data = resp.json()
            print(f"   → Source: {data['source'].upper()}")
            print(f"   → Search Time: {data['search_time']}s")
            print(f"   → Results: {len(data['results'])} items")

            # Show first result preview
            if data['results']:
                first = data['results'][0]
                if 'text' in first:
                    print(f"   → Preview: {first['text'][:80]}...")
                elif 'temperature' in first:
                    print(f"   → Weather: {first.get('city')}, {first.get('temperature')}°C")
                elif 'price' in first:
                    print(f"   → Stock: {first.get('symbol')} ${first.get('price')}")
                elif 'airline' in first:
                    print(f"   → Flight: {first.get('airline')} {first.get('flight_number')}")
        else:
            print(f"   ✗ Error: {resp.status_code}")

def main():
    print("=" * 70)
    print("ISE SERVER END-TO-END TEST")
    print("=" * 70)

    try:
        test_health()
        test_upload()
        test_rag_status()
        test_search()

        print("\n" + "=" * 70)
        print("Test complete!")
        print("=" * 70)

    except requests.exceptions.ConnectionError:
        print("\n✗ Error: Could not connect to server")
        print("   Please start the server first: python main.py")

if __name__ == "__main__":
    main()
