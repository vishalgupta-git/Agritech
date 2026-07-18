# Agritech RAG System - Complete Quick Start Guide

## 📋 Project Overview

This project implements a complete local RAG (Retrieval-Augmented Generation) system for agricultural guidance, specifically for sugarcane farming in Uttar Pradesh.

**Components:**
- `data_ingestion.py` - Ingests PDFs and creates vector database
- `gpu_api.py` - FastAPI microservice for querying the RAG system
- `test_api.py` - Test suite for the API

---

## ⚙️ Prerequisites

### System Requirements
- Python 3.11+
- Linux/Mac (or WSL on Windows)
- 8GB+ RAM
- Internet access (for first-time model downloads)

### Required Software
1. **Ollama** - For running the LLM locally
   ```bash
   # Download from https://ollama.ai
   # Or on Linux:
   curl https://ollama.ai/install.sh | sh
   ```

2. **Python Virtual Environment**
   ```bash
   # Create and activate it:
   python -m venv venv
   source venv/bin/activate      # Windows: venv\Scripts\activate
   ```

---

## 🚀 Complete Setup & Run (Step by Step)

### Step 1: Install Dependencies
```bash
# Ensure virtual environment is activated
source venv/bin/activate

# Install/update requirements
pip install -r requirements.txt -U
```

### Step 2: Prepare Training Data
```bash
# Create data directory
mkdir -p agri_data

# Copy your agricultural PDF files into agri_data/
# Example structure:
# agri_data/
#   ├── sugarcane_guide.pdf
#   ├── irrigation_practices.pdf
#   └── pest_management.pdf
```

### Step 3: Run Data Ingestion
```bash
python data_ingestion.py
```

**Expected Output:**
```
============================================================
🌾 AGRITECH LOCAL RAG DATA INGESTION PIPELINE
============================================================

✅ Loaded 5 PDF documents from './agri_data'
✅ Created 125 text chunks (size=1000, overlap=200)
🔄 Loading embedding model: all-MiniLM-L6-v2...
✅ Embedding model loaded successfully
🔄 Storing 125 chunks in ChromaDB...
✅ Successfully stored 125 chunks in ChromaDB
📁 Database persisted at: /home/vishal/Projects/Agritech/chroma_db
📚 Collection name: sugarcane_guidelines

============================================================
✨ DATA INGESTION COMPLETED SUCCESSFULLY
============================================================
```

### Step 4: Start Ollama (in a separate terminal)
```bash
# Terminal 2
# First, pull the models (one-time only)
ollama pull phi3.5

# Then start the Ollama server
ollama serve
```

**Expected Output:**
```
pulling phi3.5...
sha256: xxxxxxxxx
Done
Listening on 127.0.0.1:11434
```

### Step 5: Start the API Server (in another separate terminal)
```bash
# Terminal 3
source venv/bin/activate

# Option A: Direct with uvicorn
uvicorn gpu_api:app --host 0.0.0.0 --port 8001 --reload

# Option B: Run as Python script
python gpu_api.py
```

**Expected Output:**
```
======================================================================
🌾 AGRITECH RAG MICROSERVICE
======================================================================

📚 Documentation: http://0.0.0.0:8001/docs
🔌 Base URL: http://0.0.0.0:8001
📖 Query endpoint: POST /process-ai

🔄 Initializing RAG components...
   📦 Loading embedding model: all-MiniLM-L6-v2
   📁 Connecting to ChromaDB at ./chroma_db
   🔍 Setting up retriever (k=4)
   🤖 Connecting to Ollama at http://127.0.0.1:11434
   📢 Using model: phi3.5
   📝 Creating prompt template
   ⛓️  Building RAG chain
✅ All components initialized successfully!

INFO:     Uvicorn running on http://0.0.0.0:8001
```

### Step 6: Test the API (in a fourth terminal)
```bash
# Terminal 4
source venv/bin/activate

# Option A: Interactive test suite (recommended)
python test_api.py

# Option B: Simple curl command
curl -X POST "http://localhost:8001/process-ai" \
  -H "Content-Type: application/json" \
  -d '{"prompt": "How should I irrigate sugarcane?"}'

# Option C: Open interactive docs in browser
# Visit: http://localhost:8001/docs
```

---

## 📊 Complete Terminal Setup

For easy management, you can set up multiple terminals:

```
┌─────────────────────────────────────────────────────────┐
│ Terminal 1: Main workspace                              │
│ $ source venv/bin/activate                          │
│ $ ./Agritech                                            │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│ Terminal 2: Ollama Server                               │
│ $ ollama serve                                          │
│ ✅ Listening on 127.0.0.1:11434                        │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│ Terminal 3: FastAPI Server                              │
│ $ source venv/bin/activate                          │
│ $ uvicorn gpu_api:app --host 0.0.0.0 --port 8001       │
│ ✅ Running on http://0.0.0.0:8001                      │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│ Terminal 4: Testing & Development                       │
│ $ source venv/bin/activate                          │
│ $ python test_api.py                                    │
└─────────────────────────────────────────────────────────┘
```

---

## 🧪 Testing & Verification

### Quick Health Check
```bash
curl http://localhost:8001/health
```

### Get System Info
```bash
curl http://localhost:8001/info
```

### Send a Query
```bash
curl -X POST "http://localhost:8001/process-ai" \
  -H "Content-Type: application/json" \
  -d '{"prompt": "What is the best season to plant sugarcane?"}'
```

### Use Interactive Test Suite
```bash
python test_api.py
```

### Use Browser Documentation
Visit: **http://localhost:8001/docs**

---

## 📁 Project Structure
```
Agritech/
├── config.py                  # Shared configuration (env-overridable)
├── data_ingestion.py          # Document loading & chunking
├── gpu_api.py                 # FastAPI microservice
├── test_api.py                # Test suite
├── requirements.txt           # Python dependencies
├── chroma_db/                 # Vector database (auto-created)
├── agri_data/                 # Your PDF files go here
├── documents/
│   ├── SETUP.md              # Data ingestion guide
│   ├── API_GUIDE.md          # API documentation
│   ├── plan.md               # Project plan
│   └── flow.md               # Data flow diagram
└── venv/                    # Virtual environment (create your own)
```

---

## 🔧 Configuration

All configuration lives in `config.py` and can be overridden with environment
variables (or a `.env` file — see `.env.example`):

```bash
CHROMA_DB_PATH="./chroma_db"
CHROMA_COLLECTION_NAME="sugarcane_guidelines"
EMBEDDING_MODEL="all-MiniLM-L6-v2"
OLLAMA_BASE_URL="http://127.0.0.1:11434"
OLLAMA_MODEL="phi3.5"
RETRIEVER_K=4
```

---

## 🐛 Troubleshooting

### ❌ "Cannot connect to Ollama"
```bash
# Check if Ollama is running
curl http://127.0.0.1:11434/api/tags

# If not, start it in a separate terminal
ollama serve
```

### ❌ "ChromaDB not found"
```bash
# Make sure data ingestion completed
python data_ingestion.py
```

### ❌ "Port 8001 already in use"
```bash
# Use a different port
uvicorn gpu_api:app --port 8002
```

### ❌ "Memory error during ingestion"
```bash
# Reduce chunk size / retrieval depth via environment variables
CHUNK_SIZE=500 python data_ingestion.py
RETRIEVER_K=2 uvicorn gpu_api:app --port 8001
```

### ❌ Slow responses
- First query is slow (~10-30s) - model loading
- Subsequent queries are faster (5-15s)
- Use a GPU for better performance

---

## 📊 API Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/health` | Health check |
| GET | `/info` | System configuration |
| POST | `/process-ai` | Submit query and get answer |
| GET | `/docs` | Interactive documentation (Swagger) |
| GET | `/redoc` | API documentation (ReDoc) |

---

## 💡 Example Queries

```python
queries = [
    "What is the best season to plant sugarcane in Uttar Pradesh?",
    "How often should I irrigate sugarcane during monsoon?",
    "What fertilizer is recommended for sugarcane?",
    "How do I manage sugarcane pests?",
    "What is the ideal soil pH for sugarcane?",
    "When is the best time to harvest sugarcane?",
    "Which sugarcane varieties are suitable for UP?",
]
```

---

## 🎯 Next Steps

1. ✅ Set up PDFs in `agri_data/`
2. ✅ Run data ingestion
3. ✅ Start Ollama
4. ✅ Start API server
5. ✅ Test the system
6. ✅ Integrate with your frontend (WhatsApp, web, etc.)

---

## 📚 Useful Resources

- [LangChain Documentation](https://python.langchain.com/)
- [ChromaDB Documentation](https://docs.trychroma.com/)
- [Ollama Documentation](https://github.com/ollama/ollama)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)

---

## ✨ Features

- ✅ Completely local - no API costs
- ✅ No internet required after setup
- ✅ Fast retrieval with ChromaDB
- ✅ Lightweight embeddings (all-MiniLM-L6-v2)
- ✅ CPU/GPU compatible
- ✅ WhatsApp-friendly response format
- ✅ Source tracking for transparency
- ✅ Easy integration with web/mobile apps

---

**Happy farming! 🌾**
