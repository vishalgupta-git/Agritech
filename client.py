"""
Agritech RAG Client Library
Example integration client for using the RAG microservice
"""

import requests
import time
from typing import Optional, Dict, List, Any
import json
from dataclasses import dataclass, field


@dataclass
class RAGResponse:
    """Response from the RAG system"""
    answer: str
    sources: List[Dict[str, Any]] = field(default_factory=list)
    success: bool = True

    def __str__(self):
        return f"Answer:\n{self.answer}\n\nSources: {len(self.sources)} chunks"


class AgritechRAGClient:
    """Client for querying the Agritech RAG microservice"""

    def __init__(self, base_url: str = "http://localhost:8001", timeout: int = 120):
        """
        Initialize the RAG client

        Args:
            base_url: Base URL of the RAG API (default: http://localhost:8001)
            timeout: Request timeout in seconds (default: 120)
        """
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout

    def health_check(self) -> bool:
        """Check if the API is healthy and ready"""
        try:
            response = requests.get(f"{self.base_url}/health", timeout=5)
            if response.status_code == 200:
                data = response.json()
                components = data.get("components", {})
                return all(components.values())
            return False
        except Exception:
            return False

    def get_info(self) -> Dict[str, Any]:
        """Get system configuration information"""
        try:
            response = requests.get(f"{self.base_url}/info", timeout=5)
            return response.json() if response.status_code == 200 else {}
        except Exception:
            return {}

    def query(self, prompt: str) -> RAGResponse:
        """
        Query the RAG system with a question

        Args:
            prompt: The user's question/query

        Returns:
            RAGResponse with answer and sources

        Raises:
            ValueError: If prompt is empty
            ConnectionError: If cannot connect to API
            TimeoutError: If request times out
            Exception: For other errors
        """
        if not prompt or not prompt.strip():
            raise ValueError("Prompt cannot be empty")

        try:
            response = requests.post(
                f"{self.base_url}/process-ai",
                json={"prompt": prompt},
                timeout=self.timeout
            )

            if response.status_code == 200:
                data = response.json()

                # Sources are structured objects; tolerate the legacy
                # JSON-string format from older server versions.
                sources = []
                for source in data.get("sources", []):
                    if isinstance(source, dict):
                        sources.append(source)
                    else:
                        try:
                            sources.append(json.loads(source))
                        except (json.JSONDecodeError, TypeError):
                            sources.append({"content": str(source)})

                return RAGResponse(
                    answer=data.get("answer", ""),
                    sources=sources,
                    success=data.get("success", True)
                )
            else:
                raise Exception(f"API returned status {response.status_code}: {response.text}")

        except requests.exceptions.ConnectionError:
            raise ConnectionError(f"Cannot connect to API at {self.base_url}")
        except requests.exceptions.Timeout:
            raise TimeoutError(f"Request timed out after {self.timeout} seconds")

    def query_with_retry(self, prompt: str, max_retries: int = 3) -> Optional[RAGResponse]:
        """
        Query with automatic retry and exponential backoff on transient failures

        Args:
            prompt: The user's question
            max_retries: Maximum number of retry attempts

        Returns:
            RAGResponse if successful, None otherwise

        Raises:
            ValueError: If prompt is empty (never retried — it cannot succeed)
        """
        for attempt in range(max_retries):
            try:
                return self.query(prompt)
            except ValueError:
                raise
            except Exception as e:
                print(f"Attempt {attempt + 1} failed: {str(e)}")
                if attempt < max_retries - 1:
                    delay = 2 ** attempt
                    print(f"Retrying in {delay}s...")
                    time.sleep(delay)
                else:
                    print(f"Failed after {max_retries} attempts")
        return None


# ============================================================================
# EXAMPLE USAGE
# ============================================================================

def example_basic_usage():
    """Basic usage example"""
    print("\n" + "="*70)
    print("EXAMPLE 1: Basic Usage")
    print("="*70 + "\n")

    client = AgritechRAGClient()

    is_healthy = client.health_check()
    print(f"API Health: {'✅ Healthy' if is_healthy else '❌ Unhealthy'}")

    if not is_healthy:
        print("API is not ready. Make sure to start it first!")
        return

    question = "How often should I irrigate sugarcane?"
    print(f"\nQuestion: {question}")

    try:
        response = client.query(question)
        print(f"\nAnswer:\n{response.answer}")
        print(f"\nSources ({len(response.sources)} chunks):")
        for i, source in enumerate(response.sources, 1):
            content = source.get("content", str(source))[:100] if isinstance(source, dict) else str(source)[:100]
            print(f"  {i}. {content}...")
    except Exception as e:
        print(f"Error: {str(e)}")


def example_multiple_queries():
    """Example with multiple queries"""
    print("\n" + "="*70)
    print("EXAMPLE 2: Multiple Queries")
    print("="*70 + "\n")

    client = AgritechRAGClient()

    questions = [
        "What is the ideal soil pH for sugarcane?",
        "When should I harvest sugarcane?",
        "Which varieties of sugarcane are suitable for Uttar Pradesh?",
    ]

    for i, question in enumerate(questions, 1):
        print(f"\n{i}. Question: {question}")
        try:
            response = client.query(question)
            print(f"   Answer: {response.answer[:100]}...")
        except Exception as e:
            print(f"   Error: {str(e)}")


def example_whatsapp_bot():
    """Example for WhatsApp bot integration"""
    print("\n" + "="*70)
    print("EXAMPLE 3: WhatsApp Bot Integration")
    print("="*70 + "\n")

    client = AgritechRAGClient()

    def handle_farmer_message(message: str) -> str:
        """
        Handle a farmer's message and return the AI response.
        This can be integrated with WhatsApp API.
        """
        try:
            response = client.query(message)
            whatsapp_response = f"🌾 {response.answer}"
            if response.sources:
                whatsapp_response += "\n\n📚 _Based on knowledge base_"
            return whatsapp_response
        except Exception as e:
            return f"Sorry! I couldn't answer your question. Please try again.\n(Error: {str(e)})"

    farmer_messages = [
        "sugarcane ki kheti mein paani kitni baar dalna chahiye?",
        "What is the best time to plant sugarcane?",
        "कब गन्ने की कटाई करनी चाहिए?",
    ]

    print("📱 Simulating WhatsApp conversation:\n")
    for msg in farmer_messages:
        print(f"👨‍🌾 Farmer: {msg}")
        print(f"🤖 Agribot: {handle_farmer_message(msg)}")
        print("-" * 70)


def example_batch_processing():
    """Example for batch processing multiple queries"""
    print("\n" + "="*70)
    print("EXAMPLE 4: Batch Processing")
    print("="*70 + "\n")

    client = AgritechRAGClient()

    queries = [
        "What fertilizer for sugarcane?",
        "How to manage pests?",
        "Soil preparation steps?",
    ]

    results = []
    for query in queries:
        print(f"Processing: {query}...", end=" ", flush=True)
        try:
            response = client.query(query)
            results.append({"query": query, "answer": response.answer, "status": "success"})
            print("✅")
        except Exception as e:
            results.append({"query": query, "error": str(e), "status": "failed"})
            print("❌")

    successful = sum(1 for r in results if r["status"] == "success")
    print(f"\n{'='*70}")
    print(f"Processed: {len(results)} queries | Successful: {successful}/{len(results)}")
    print(f"{'='*70}\n")

    with open("batch_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print("📁 Results saved to batch_results.json")


def example_error_handling():
    """Example with proper error handling"""
    print("\n" + "="*70)
    print("EXAMPLE 5: Error Handling with Retry")
    print("="*70 + "\n")

    client = AgritechRAGClient(timeout=120)

    print("Testing query with automatic retry...\n")
    response = client.query_with_retry(
        "What is the best season for sugarcane planting?",
        max_retries=3
    )

    if response:
        print("✅ Success!")
        print(f"Answer: {response.answer[:100]}...")
    else:
        print("❌ Failed after retries")


if __name__ == "__main__":
    import sys

    examples = {
        "1": example_basic_usage,
        "2": example_multiple_queries,
        "3": example_whatsapp_bot,
        "4": example_batch_processing,
        "5": example_error_handling,
    }

    if len(sys.argv) > 1 and sys.argv[1] in examples:
        examples[sys.argv[1]]()
    else:
        print("\n" + "="*70)
        print("Agritech RAG Client - Example Usage")
        print("="*70)
        print("\nRun examples with:")
        print("  python client.py 1  - Basic usage")
        print("  python client.py 2  - Multiple queries")
        print("  python client.py 3  - WhatsApp bot integration")
        print("  python client.py 4  - Batch processing")
        print("  python client.py 5  - Error handling with retry")
        print("\nOr import in your code:")
        print("  from client import AgritechRAGClient")
        print("  client = AgritechRAGClient()")
        print("  response = client.query('Your question here')")
        print("="*70 + "\n")