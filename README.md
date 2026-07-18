# Agritech RAG System - Complete Solution

A complete local Retrieval-Augmented Generation (RAG) system for agricultural guidance, built with LangChain, ChromaDB, and Ollama.

> Fully self-hosted, source-grounded, **zero API cost** — built to give farmers accurate answers from real agricultural documents instead of generic LLM output.

**Tech:** Python · LangChain (LCEL) · ChromaDB · Ollama (phi3.5) · FastAPI · HuggingFace embeddings · pypdf

## 🎯 What This Project Does

Enables farmers in Uttar Pradesh to ask questions about sugarcane cultivation and receive expert guidance powered by:
- Local PDF documents about farming practices
- Vector embeddings for semantic search
- Local LLM (Ollama phi3.5) for answer generation
- **Zero API costs** - Everything runs locally

## 📦 Project Structure

```
Agritech/
├── 📄 Core Scripts
│   ├── config.py               # Shared configuration (env-overridable)
│   ├── data_ingestion.py       # Load PDFs → Create embeddings → Store in ChromaDB
│   ├── gpu_api.py              # FastAPI microservice for querying
│   ├── test_api.py             # Comprehensive testing suite
│   └── client.py               # Client library for integration
│
├── 📚 Documentation
│   ├── QUICKSTART.md           # Complete setup & run guide
│   ├── documents/SETUP.md      # Data ingestion details
│   ├── documents/API_GUIDE.md  # API endpoints & examples
│   ├── documents/plan.md       # Project planning
│   └── documents/flow.md       # Data flow architecture
│
├── 📁 Data & Configuration
│   ├── agri_data/              # Your PDF files go here
│   ├── chroma_db/              # Vector database (auto-created)
│   ├── requirements.txt        # Python dependencies
│   ├── .env.example            # Environment variable template
│   ├── .gitignore             # Git configuration
│   └── venv/                  # Virtual environment (create your own)
```

## 🚀 Quick Start (5 minutes)

### 1. Install Dependencies
```bash
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure environment variables
```bash
cp .env.example .env
# Open .env and fill in your own values (e.g. your HuggingFace token)
```

### 3. Add PDFs
```bash
mkdir -p agri_data
# Copy your agricultural PDF files into agri_data/
```

### 4. Create Vector Database
```bash
python data_ingestion.py
```

### 5. Start Services (in separate terminals)

**Terminal 1 - Ollama:**
```bash
ollama serve
```

**Terminal 2 - API Server:**
```bash
source venv/bin/activate
uvicorn gpu_api:app --host 0.0.0.0 --port 8001
```

**Terminal 3 - Test:**
```bash
source venv/bin/activate
python test_api.py
```

## 🔌 API Endpoints

### Health Check
```bash
GET /health
```

### Get System Info
```bash
GET /info
```

### Ask a Question (Main Endpoint)
```bash
POST /process-ai
{"prompt": "How often should I irrigate sugarcane?"}
```

### Interactive Documentation
```
http://localhost:8001/docs
```

## 📝 Example Usage

### Direct API Call
```bash
curl -X POST "http://localhost:8001/process-ai" \
  -H "Content-Type: application/json" \
  -d '{"prompt": "What fertilizer prevents sugarcane yellowing?"}'
```

### Python Client
```python
from client import AgritechRAGClient

client = AgritechRAGClient()
response = client.query("What is the best planting season?")
print(response.answer)
```

### WhatsApp Bot Integration
```python
from client import AgritechRAGClient

client = AgritechRAGClient()

def handle_message(farmer_message):
    response = client.query(farmer_message)
    return f"🌾 {response.answer}"
```

## 🏗️ System Architecture

```mermaid
flowchart TB
    subgraph ING["Ingestion Pipeline · one-time setup"]
        direction LR
        PDF[Agricultural PDFs<br/>agri_data/*.pdf] --> LOAD[PyPDF Loader]
        LOAD --> SPLIT[Text Splitter<br/>1000 / 200 overlap]
        SPLIT --> EMB[HuggingFace Embeddings<br/>all-MiniLM-L6-v2]
    end

    EMB -->|store vectors| CHROMA[(ChromaDB<br/>Vector Store)]

    subgraph QRY["Query Pipeline · runtime"]
        direction LR
        Q([Farmer's Question]) --> API[FastAPI<br/>/process-ai]
        API -->|semantic search| CHROMA
        CHROMA -->|top-k chunks| CHAIN[LangChain LCEL<br/>context + prompt]
        CHAIN --> LLM[Ollama · phi3.5<br/>local LLM]
        LLM --> RESP([Answer + Source Chunks])
    end

    classDef io fill:#2d6a4f,color:#ffffff,stroke:#1b4332,stroke-width:2px;
    classDef proc fill:#e9f5ee,color:#1b4332,stroke:#52b788,stroke-width:1.5px;
    classDef store fill:#e76f51,color:#ffffff,stroke:#c1432a,stroke-width:2px;
    classDef ai fill:#5a4fcf,color:#ffffff,stroke:#3d34a3,stroke-width:2px;
    class Q,RESP io;
    class PDF,LOAD,SPLIT,API proc;
    class EMB,CHAIN,LLM ai;
    class CHROMA store;
    style ING fill:#f8fbf9,stroke:#b7e4c7,stroke-width:1px;
    style QRY fill:#f5f3ff,stroke:#c9c2f5,stroke-width:1px;
```

<details>
<summary>Text version of the diagram</summary>

```
┌─────────────────────────────────────────────┐
│         Farmer's Question                   │
│   "How to treat leaf spots?"                │
└────────────────┬────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────┐
│      FastAPI End Point /process-ai          │
└────────────────┬────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────┐
│    ChromaDB Vector Similarity Search        │
│  (Retrieve top 4 most relevant chunks)      │
└────────────────┬────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────┐
│   LangChain RAG Chain with PromptTemplate   │
│  (Construct context + question)             │
└────────────────┬────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────┐
│   Ollama phi3.5 LLM Inference               │
│  (Generate expert agronomist answer)        │
└────────────────┬────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────┐
│  JSON Response with Answer + Sources        │
│  {"answer": "...", "sources": [...]}        │
└─────────────────────────────────────────────┘
```

</details>

## 🎯 Components Explained

### 1. Data Ingestion (`data_ingestion.py`)
- Loads PDFs from `./agri_data/`
- Splits into 1000-char chunks with 200-char overlap
- Generates embeddings using `all-MiniLM-L6-v2`
- Stores in ChromaDB at `./chroma_db`

### 2. API Server (`gpu_api.py`)
- FastAPI microservice on port 8001
- Loads ChromaDB and initializes retriever
- Connects to Ollama phi3.5
- Processes queries using RAG chain
- Returns JSON with answer + sources

### 3. Test Suite (`test_api.py`)
- Health checks
- Configuration verification
- Query testing
- Interactive test mode

### 4. Client Library (`client.py`)
- Easy-to-use Python client
- Integration examples (WhatsApp, web, batch processing)
- Error handling with retry logic
- Ready for production use

## 📊 Tech Stack

| Component | Purpose |
|-----------|---------|
| **LangChain** | RAG framework & LCEL chains |
| **ChromaDB** | Vector database for embeddings |
| **Ollama** | Local LLM inference |
| **FastAPI** | REST API server |
| **HuggingFace** | Embeddings model (all-MiniLM-L6-v2) |
| **pypdf** | PDF document loading |

## ⚙️ Configuration

All settings live in `config.py` and can be overridden via environment
variables or a `.env` file (see `.env.example` for the full list):

```bash
CHROMA_DB_PATH="./chroma_db"                 # Vector DB location
CHROMA_COLLECTION_NAME="sugarcane_guidelines" # ChromaDB collection
EMBEDDING_MODEL="all-MiniLM-L6-v2"           # Local embeddings
OLLAMA_BASE_URL="http://127.0.0.1:11434"     # Ollama server URL
OLLAMA_MODEL="phi3.5"                        # LLM model name
RETRIEVER_K=4                                # Top-K chunks to retrieve
ALLOWED_ORIGINS=""                           # Comma-separated CORS origins
```

> 💡 Multilingual queries (Hindi/Hinglish) retrieve poorly with the default
> English-only embedding model. To support them, set
> `EMBEDDING_MODEL="paraphrase-multilingual-MiniLM-L12-v2"` and re-run
> `python data_ingestion.py` (ingestion and querying must use the same model).

## 🧪 Testing

### Run Full Test Suite
```bash
python test_api.py
```

### Run Specific Example
```bash
python client.py 1  # Basic usage
python client.py 2  # Multiple queries
python client.py 3  # WhatsApp bot
python client.py 4  # Batch processing
python client.py 5  # Error handling
```

## 📈 Performance

- **Model Load Time**: ~10-30s (first request)
- **Query Response**: 5-15s (typical)
- **CPU Memory**: 2-4GB
- **GPU Memory**: 0-2GB (if using GPU)

## 🔐 Privacy & Cost

✅ **Completely Private**
- No data leaves your system
- Everything runs locally
- No API keys required

✅ **Zero Costs**
- All models are open-source
- No subscription fees
- No per-query charges

## 🐛 Troubleshooting

### API Won't Start
```bash
# Check Ollama is running
curl http://127.0.0.1:11434/api/tags

# Check ChromaDB exists
ls -la chroma_db/

# Check ports are free
netstat -tuln | grep 8001
```

### No PDFs Loaded
```bash
# Verify agri_data directory
ls -la agri_data/

# Move PDFs to agri_data
mv *.pdf agri_data/

# Re-run ingestion
python data_ingestion.py
```

### Slow Responses
- First query: Normal (model loading)
- Subsequent: Should be faster
- Add GPU for acceleration

## 📚 Documentation

Comprehensive guides included:

- **[QUICKSTART.md](QUICKSTART.md)** - Complete setup guide
- **[documents/SETUP.md](documents/SETUP.md)** - Data ingestion details
- **[documents/API_GUIDE.md](documents/API_GUIDE.md)** - API documentation
- **[documents/flow.md](documents/flow.md)** - System architecture

## 🎓 Example Queries

Test with these agricultural questions:

- "What is the best season to plant sugarcane in UP?"
- "How often should I irrigate sugarcane?"
- "What fertilizer prevents sugarcane yellowing?"
- "How to manage sugarcane pests?"
- "What is the ideal soil pH for sugarcane?"
- "When is the best harvest time?"
- "Which varieties suit the UP climate?"

## 🚀 Next Steps

1. ✅ Add PDFs to `agri_data/`
2. ✅ Run data ingestion
3. ✅ Start Ollama & API
4. ✅ Test with `test_api.py`
5. ✅ Integrate with your app using `client.py`
6. ✅ Deploy to production

## 📞 Integration Examples

### Web Application
```python
from fastapi import FastAPI
from client import AgritechRAGClient

app = FastAPI()
rag_client = AgritechRAGClient()

@app.post("/ask")
async def ask_question(question: str):
    response = rag_client.query(question)
    return {"answer": response.answer}
```

### WhatsApp Bot
```python
from client import AgritechRAGClient

client = AgritechRAGClient()

def reply_farmer(message):
    response = client.query(message)
    return f"🌾 {response.answer}\n\n_Agritech Bot_"
```

### Telegram Bot
```python
from client import AgritechRAGClient

rag = AgritechRAGClient()

async def handle_message(update, context):
    response = rag.query(update.message.text)
    await update.message.reply_text(response.answer)
```

## 📄 License

Released under the [MIT License](LICENSE).

## 👨‍💻 Author

**Vishal Gupta** — AI/ML Engineer
GitHub: [@vishalgupta-git](https://github.com/vishalgupta-git)

---

**Built with ❤️ for farmers**

*Making agricultural wisdom accessible through AI* 🌾
