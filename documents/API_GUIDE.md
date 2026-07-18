# Agritech RAG Microservice API Guide

## Overview

The `gpu_api.py` is a FastAPI application that provides a `/process-ai` endpoint for querying your local RAG system using ChromaDB and Ollama.

## Prerequisites

1. **ChromaDB Database**: Run the data ingestion script first
   ```bash
   python data_ingestion.py
   ```

2. **Ollama Running Locally**: Make sure Ollama is running with the phi3.5 model
   ```bash
   ollama pull phi3.5
   ollama serve
   ```
   (Ollama runs on http://127.0.0.1:11434 by default)

3. **Dependencies**: Install from requirements.txt
   ```bash
   pip install -r requirements.txt
   ```

## Starting the API

### Option 1: Direct Command
```bash
uvicorn gpu_api:app --host 0.0.0.0 --port 8001 --reload
```

### Option 2: Run as Script
```bash
python gpu_api.py
```

Both will start the API on **http://0.0.0.0:8001**

## Endpoints

### 1. Health Check
**GET** `/health`

Check if all components are initialized.

```bash
curl http://localhost:8001/health
```

**Response:**
```json
{
  "status": "healthy",
  "service": "Agritech RAG Microservice",
  "components": {
    "chromadb": true,
    "ollama": true,
    "chain": true
  }
}
```

---

### 2. Configuration Info
**GET** `/info`

Get the system configuration details.

```bash
curl http://localhost:8001/info
```

**Response:**
```json
{
  "service": "Agritech RAG Microservice",
  "version": "1.0.0",
  "configuration": {
    "chroma_db_path": "./chroma_db",
    "collection_name": "sugarcane_guidelines",
    "embedding_model": "all-MiniLM-L6-v2",
    "ollama_base_url": "http://127.0.0.1:11434",
    "ollama_model": "phi3.5",
    "retriever_k": 4
  },
  "endpoints": {
    "health": "/health",
    "info": "/info",
    "process_query": "/process-ai"
  }
}
```

---

### 3. Process Query (Main Endpoint)
**POST** `/process-ai`

Submit a farmer's question and get an AI-generated answer based on your knowledge base.

#### Request
```json
{
  "prompt": "What is the best season to plant sugarcane in Uttar Pradesh?"
}
```

#### Example with cURL
```bash
curl -X POST "http://localhost:8001/process-ai" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "How often should I irrigate sugarcane during the monsoon season?"
  }'
```

#### Example with Python
```python
import requests

url = "http://localhost:8001/process-ai"
payload = {
    "prompt": "What fertilizer should I use for sugarcane cultivation?"
}

response = requests.post(url, json=payload)
data = response.json()

print("Answer:")
print(data["answer"])
print("\nSources:")
for source in data.get("sources", []):
    print(f"  - {source}")
```

#### Response
```json
{
  "answer": "Based on sugarcane cultivation best practices, the monsoon season requires careful irrigation management. During heavy rainfall, reduce irrigation frequency to prevent waterlogging. Maintain soil moisture at 70-80% of field capacity. In light monsoon years, irrigate every 10-15 days. After monsoon, increase irrigation to every 5-7 days. Monitor soil conditions regularly.",
  "sources": [
    {
      "chunk_id": 1,
      "content": "Irrigation management during monsoon season...",
      "metadata": {"source": "sugarcane_guide_2024.pdf", "page": 12}
    },
    {
      "chunk_id": 2,
      "content": "Field capacity and moisture retention...",
      "metadata": {"source": "irrigation_practices.pdf", "page": 8}
    }
  ],
  "success": true
}
```

---

## Interactive API Documentation

Once the API is running, access the interactive documentation:

- **Swagger UI**: http://localhost:8001/docs
- **ReDoc**: http://localhost:8001/redoc

These allow you to test endpoints directly from your browser!

---

## Example Queries for Testing

```python
queries = [
    "What is the ideal soil pH for sugarcane cultivation?",
    "How do I manage sugarcane pests in Uttar Pradesh?",
    "What is the recommended planting density for sugarcane?",
    "When should I harvest sugarcane for maximum juice content?",
    "Which varieties of sugarcane are best for UP climate?",
]
```

---

## Architecture Details

### RAG Pipeline Flow
1. **Retrieval**: Query fetches top 4 most relevant chunks from ChromaDB
2. **Augmentation**: Retrieved chunks are formatted into the LLM prompt
3. **Generation**: Ollama phi3.5 model generates the answer
4. **Post-processing**: Answer is formatted for WhatsApp compatibility

### Prompt Template
The system uses a custom prompt that:
- Instructs the LLM to act as a sugarcane agronomist specialist
- Restricts answers to ONLY the provided context
- Requires concise, WhatsApp-friendly formatting
- Ensures practical, actionable advice

### Configuration
All settings live in `config.py` and can be overridden via environment
variables or a `.env` file (see `.env.example`):
```bash
CHROMA_DB_PATH="./chroma_db"                  # Path to vector database
CHROMA_COLLECTION_NAME="sugarcane_guidelines" # ChromaDB collection name
EMBEDDING_MODEL="all-MiniLM-L6-v2"            # Same model used for ingestion
OLLAMA_BASE_URL="http://127.0.0.1:11434"      # Ollama server URL
OLLAMA_MODEL="phi3.5"                         # Model to use
RETRIEVER_K=4                                 # Number of chunks to retrieve
ALLOWED_ORIGINS=""                            # Comma-separated CORS origins
```

---

## Troubleshooting

### ❌ "ChromaDB directory not found"
- Ensure you've run `data_ingestion.py` first
- Verify `./chroma_db` directory exists

### ❌ "Failed to connect to Ollama"
- Check Ollama is running: `ollama serve`
- Verify it's accessible at http://127.0.0.1:11434
- Ensure phi3.5 model is installed: `ollama pull phi3.5`

### ❌ "Connection refused on port 8001"
- Port already in use? Try: `uvicorn gpu_api:app --port 8002`

### ⚠️ Slow response times
- First query might be slow while Ollama loads the model
- Subsequent queries are faster
- Consider using a GPU for better performance

---

## Integration with Frontend

For WhatsApp or Telegram bot integration, use the Python `requests` library:

```python
import requests
import json

def query_agritech_api(user_question):
    url = "http://localhost:8001/process-ai"
    
    response = requests.post(url, json={"prompt": user_question})
    
    if response.status_code == 200:
        data = response.json()
        answer = data["answer"]
        return answer
    else:
        return "Sorry, I couldn't process your question. Please try again."

# Usage
farmer_question = "How do I treat sugarcane leaf spots?"
answer = query_agritech_api(farmer_question)
print(answer)
```

---

## Performance Notes

- **Model Load Time**: ~10-30 seconds on first request (Ollama loads phi3.5)
- **Query Response**: 5-15 seconds depending on CPU/GPU
- **Memory**: ~4GB for embeddings + Ollama model
- **Concurrent Requests**: Sequential processing (one at a time per default)

---

## Next Steps

1. ✅ Populate `./agri_data/` with agricultural PDFs
2. ✅ Run `data_ingestion.py` to index documents
3. ✅ Ensure Ollama is running with phi3.5
4. ✅ Start the API with `uvicorn gpu_api:app --host 0.0.0.0 --port 8001`
5. ✅ Test via `/docs` UI or use curl/Python
6. ✅ Integrate with frontend or bot
