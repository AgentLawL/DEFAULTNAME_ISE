#!/usr/bin/env python3
"""
Demo script to test the chat endpoint
Shows how the chatbot returns answers with sources like Perplexica
"""
import requests
import json

API_BASE = "http://localhost:8000"

def test_chat():
    """Test the non-streaming chat endpoint"""
    print("=" * 60)
    print("Testing Chat Endpoint (Perplexica-style)")
    print("=" * 60)

    # Test query
    query = "What is the weather like?"

    payload = {
        "query": query,
        "history": []
    }

    print(f"\n📝 Query: {query}")
    print("\n⏳ Sending request...\n")

    response = requests.post(f"{API_BASE}/chat", json=payload)

    if response.status_code == 200:
        data = response.json()

        print("✅ Chat Response:")
        print("-" * 60)
        print(f"\n💬 Answer:\n{data['answer']}\n")

        print("📚 Sources:")
        for i, source in enumerate(data['sources'], 1):
            print(f"  {i}. {source['title']} ({source['url']})")

        print(f"\n🔍 Source Type: {data['source_type']}")
        print("-" * 60)
    else:
        print(f"❌ Error: {response.status_code}")
        print(response.text)

def test_streaming():
    """Test the streaming chat endpoint"""
    print("\n" + "=" * 60)
    print("Testing Streaming Chat Endpoint")
    print("=" * 60)

    query = "Explain quantum computing"

    payload = {
        "query": query,
        "history": []
    }

    print(f"\n📝 Query: {query}")
    print("\n⏳ Streaming response...\n")

    response = requests.post(f"{API_BASE}/chat/stream", json=payload, stream=True)

    if response.status_code == 200:
        print("✅ Streaming Output:")
        print("-" * 60)

        answer_parts = []
        sources = []

        for line in response.iter_lines():
            if line:
                try:
                    data = json.loads(line.decode('utf-8'))

                    if data['type'] == 'sources':
                        sources = data['data']
                        print("\n📚 Sources received:")
                        for i, source in enumerate(sources, 1):
                            print(f"  {i}. {source['title']}")
                        print("\n💬 Answer:")

                    elif data['type'] == 'message':
                        # Print each chunk as it arrives
                        print(data['data'], end='', flush=True)
                        answer_parts.append(data['data'])

                    elif data['type'] == 'messageEnd':
                        print("\n")
                        print("-" * 60)
                        print("✅ Streaming complete!")
                        break

                    elif data['type'] == 'error':
                        print(f"\n❌ Error: {data['data']}")
                        break

                except json.JSONDecodeError:
                    pass
    else:
        print(f"❌ Error: {response.status_code}")

if __name__ == "__main__":
    try:
        # Test health endpoint first
        health = requests.get(f"{API_BASE}/health")
        if health.status_code == 200:
            print(f"✅ Server is healthy: {health.json()}\n")

        # Test both endpoints
        test_chat()
        test_streaming()

    except requests.exceptions.ConnectionError:
        print("❌ Error: Cannot connect to server. Is it running on http://localhost:8000?")
    except Exception as e:
        print(f"❌ Error: {e}")
