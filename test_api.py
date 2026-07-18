"""
Test script for the Agritech RAG Microservice
Tests all endpoints and provides examples of API usage
"""

import requests
import json
import time
from typing import Dict, Any
import sys

# Configuration
API_BASE_URL = "http://localhost:8001"
HEALTH_CHECK_TIMEOUT = 5  # seconds

# Sample test queries
TEST_QUERIES = [
    "What is the best season to plant sugarcane in Uttar Pradesh?",
    "How often should I irrigate sugarcane?",
    "What fertilizer is recommended for sugarcane?",
    "How do I manage sugarcane pests?",
    "What is the ideal soil pH for sugarcane cultivation?",
]


def colored_print(message: str, color: str = "white"):
    """Print colored text."""
    colors = {
        "green": "\033[92m",
        "red": "\033[91m",
        "yellow": "\033[93m",
        "blue": "\033[94m",
        "white": "\033[97m",
        "reset": "\033[0m",
    }
    print(f"{colors.get(color, colors['white'])}{message}{colors['reset']}")


def test_health_check() -> bool:
    """Test the health check endpoint."""
    colored_print("\n" + "="*70, "blue")
    colored_print("🏥 Testing Health Check", "blue")
    colored_print("="*70, "blue")
    
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=HEALTH_CHECK_TIMEOUT)
        
        if response.status_code == 200:
            data = response.json()
            colored_print("✅ Health check passed!", "green")
            print(json.dumps(data, indent=2))
            
            # Check if all components are ready
            all_ready = all(data.get("components", {}).values())
            if all_ready:
                colored_print("✅ All components are initialized", "green")
                return True
            else:
                colored_print("⚠️  Some components are not ready", "yellow")
                return False
        else:
            colored_print(f"❌ Health check failed: {response.status_code}", "red")
            return False
    
    except requests.exceptions.ConnectionError:
        colored_print("❌ Cannot connect to API. Is it running?", "red")
        colored_print(f"   Try: uvicorn gpu_api:app --host 0.0.0.0 --port 8001", "yellow")
        return False
    except Exception as e:
        colored_print(f"❌ Error during health check: {str(e)}", "red")
        return False


def test_info() -> bool:
    """Test the info endpoint."""
    colored_print("\n" + "="*70, "blue")
    colored_print("ℹ️  Testing Info Endpoint", "blue")
    colored_print("="*70, "blue")
    
    try:
        response = requests.get(f"{API_BASE_URL}/info")
        
        if response.status_code == 200:
            data = response.json()
            colored_print("✅ Info endpoint working!", "green")
            print(f"\nService: {data.get('service')}")
            print(f"Version: {data.get('version')}")
            print("\nConfiguration:")
            for key, value in data.get("configuration", {}).items():
                print(f"  {key}: {value}")
            return True
        else:
            colored_print(f"❌ Info endpoint failed: {response.status_code}", "red")
            return False
    
    except Exception as e:
        colored_print(f"❌ Error: {str(e)}", "red")
        return False


def test_query(prompt: str) -> bool:
    """Test the query endpoint with a specific prompt."""
    colored_print(f"\n{'='*70}", "blue")
    colored_print(f"🌾 Testing Query Endpoint", "blue")
    colored_print(f"{'='*70}", "blue")
    colored_print(f"\n📝 Question: {prompt}", "white")
    
    try:
        payload = {"prompt": prompt}
        
        colored_print("\n⏳ Sending request to /process-ai...", "yellow")
        start_time = time.time()
        
        response = requests.post(
            f"{API_BASE_URL}/process-ai",
            json=payload,
            timeout=120  # 2 minute timeout for LLM
        )
        
        elapsed_time = time.time() - start_time
        
        if response.status_code == 200:
            data = response.json()
            
            colored_print(f"\n✅ Response received in {elapsed_time:.2f}s", "green")
            
            print("\n" + "-"*70)
            colored_print("📄 ANSWER:", "white")
            print("-"*70)
            print(data.get("answer", "No answer provided"))
            
            sources = data.get("sources", [])
            if sources:
                print("\n" + "-"*70)
                colored_print(f"📚 SOURCES ({len(sources)} chunks retrieved):", "white")
                print("-"*70)
                for i, source in enumerate(sources, 1):
                    # Sources are structured objects; tolerate the legacy
                    # JSON-string format from older server versions.
                    if not isinstance(source, dict):
                        try:
                            source = json.loads(source)
                        except (json.JSONDecodeError, TypeError):
                            source = {"content": str(source)}
                    print(f"\n[Chunk {source.get('chunk_id', i)}]")
                    print(f"Content: {source.get('content', 'N/A')}")
                    if source.get('metadata'):
                        print(f"Metadata: {source['metadata']}")
            
            return True
        
        else:
            colored_print(f"❌ Query failed with status {response.status_code}", "red")
            print(f"Response: {response.text}")
            return False
    
    except requests.exceptions.Timeout:
        colored_print(f"❌ Request timeout (took more than 120 seconds)", "red")
        return False
    except requests.exceptions.ConnectionError:
        colored_print("❌ Cannot connect to API", "red")
        return False
    except Exception as e:
        colored_print(f"❌ Error: {str(e)}", "red")
        return False


def main():
    """Run all tests."""
    colored_print("\n" + "="*70, "green")
    colored_print("🌾 AGRITECH RAG MICROSERVICE - TEST SUITE", "green")
    colored_print("="*70, "green")
    
    # Phase 1: Health check
    colored_print("\n📊 PHASE 1: Health Checks", "blue")
    health_ok = test_health_check()
    
    if not health_ok:
        colored_print("\n⚠️  Cannot proceed without healthy API", "yellow")
        sys.exit(1)
    
    # Phase 2: Info check
    colored_print("\n📊 PHASE 2: Configuration Info", "blue")
    info_ok = test_info()
    
    # Phase 3: Query tests
    if info_ok:
        colored_print("\n📊 PHASE 3: Query Testing", "blue")
        
        # First query
        colored_print("\nStarting query tests...", "yellow")
        test_query(TEST_QUERIES[0])
        
        # Ask if user wants more tests
        colored_print("\n" + "="*70, "blue")
        colored_print("Test suite partially complete!", "green")
        colored_print("\nWould you like to test more queries? (y/n)", "yellow")
        
        try:
            user_input = input().lower().strip()
            
            if user_input == 'y':
                for query in TEST_QUERIES[1:]:
                    colored_print(f"\n{'='*70}", "blue")
                    colored_print("Continue testing? (y/n)", "yellow")
                    if input().lower().strip() != 'y':
                        break
                    test_query(query)
        except KeyboardInterrupt:
            colored_print("\n\n⏸️  Testing interrupted by user", "yellow")
    
    colored_print("\n" + "="*70, "green")
    colored_print("✅ TEST SUITE COMPLETED", "green")
    colored_print("="*70 + "\n", "green")


if __name__ == "__main__":
    main()
