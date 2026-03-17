"""
Local RAG Microservice for Agritech
FastAPI application that processes farmer queries using ChromaDB + Ollama
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_ollama import OllamaLLM
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
import os
from typing import Optional, List
import json
from dotenv import load_dotenv

load_dotenv()

# Pydantic models for request/response
class QueryRequest(BaseModel):
    """Input payload for the query endpoint"""
    prompt: str


class QueryResponse(BaseModel):
    """Output payload from the query endpoint"""
    answer: str
    sources: Optional[List[str]] = None
    success: bool = True


# Initialize FastAPI app
app = FastAPI(
    title="Agritech RAG Microservice",
    description="Local RAG system for sugarcane farming guidance in Uttar Pradesh",
    version="1.0.0"
)


# ============================================================================
# CONFIGURATION
# ============================================================================

CHROMA_DB_PATH = "./chroma_db"
COLLECTION_NAME = "sugarcane_guidelines"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
OLLAMA_BASE_URL = "http://127.0.0.1:11434"
OLLAMA_MODEL = "phi3.5"
RETRIEVER_K = 4


# ============================================================================
# GLOBAL COMPONENTS (Lazy loaded)
# ============================================================================

embeddings = None
vector_store = None
retriever = None
llm = None
chain = None


def initialize_components():
    """Initialize all RAG components on startup."""
    global embeddings, vector_store, retriever, llm, chain

    try:
        print("🔄 Initializing RAG components...")

        # Initialize embeddings
        print(f"   📦 Loading embedding model: {EMBEDDING_MODEL}")
        embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)

        # Load ChromaDB
        print(f"   📁 Connecting to ChromaDB at {CHROMA_DB_PATH}")
        if not os.path.exists(CHROMA_DB_PATH):
            raise FileNotFoundError(f"ChromaDB directory not found at {CHROMA_DB_PATH}")

        vector_store = Chroma(
            collection_name=COLLECTION_NAME,
            embedding_function=embeddings,
            persist_directory=CHROMA_DB_PATH
        )

        # Initialize retriever
        print(f"   🔍 Setting up retriever (k={RETRIEVER_K})")
        retriever = vector_store.as_retriever(search_kwargs={"k": RETRIEVER_K})

        # Initialize Ollama LLM
        print(f"   🤖 Connecting to Ollama at {OLLAMA_BASE_URL}")
        print(f"   📢 Using model: {OLLAMA_MODEL}")
        llm = OllamaLLM(
            base_url=OLLAMA_BASE_URL,
            model=OLLAMA_MODEL,
        )

        # Create prompt template
        print("   📝 Creating prompt template")
        prompt_template = PromptTemplate(
            input_variables=["context", "question"],
            template="""You are an expert agronomist specializing in sugarcane cultivation in Uttar Pradesh.

Your task is to answer the farmer's question based ONLY on the provided context below. 

IMPORTANT INSTRUCTIONS:
- Answer ONLY using information from the provided context
- If the context doesn't contain the answer, say "I don't have information about this in my knowledge base"
- Format your response for WhatsApp: use short paragraphs, clear language, no jargon
- Be concise and practical
- Include actionable advice when possible

CONTEXT:
{context}

FARMER'S QUESTION:
{question}

ANSWER:"""
        )

        # Build LCEL chain
        print("   ⛓️  Building RAG chain")

        def format_docs(docs):
            return "\n\n".join(doc.page_content for doc in docs)

        chain = (
            {
                "context": retriever | format_docs,
                "question": RunnablePassthrough()
            }
            | prompt_template
            | llm
            | StrOutputParser()
        )

        print("✅ All components initialized successfully!\n")

    except FileNotFoundError as e:
        print(f"❌ Initialization error: {e}")
        raise
    except Exception as e:
        print(f"❌ Unexpected error during initialization: {e}")
        raise


# ============================================================================
# STARTUP EVENT
# ============================================================================

@app.on_event("startup")
async def startup_event():
    """Initialize components on application startup."""
    initialize_components()


# ============================================================================
# HEALTH CHECK ENDPOINT
# ============================================================================

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "Agritech RAG Microservice",
        "components": {
            "chromadb": vector_store is not None,
            "ollama": llm is not None,
            "chain": chain is not None
        }
    }


# ============================================================================
# MAIN QUERY ENDPOINT
# ============================================================================

@app.post("/process-ai", response_model=QueryResponse)
async def process_query(request: QueryRequest) -> QueryResponse:
    """
    Process a farmer's question using the RAG pipeline.

    Args:
        request: QueryRequest with 'prompt' field containing the question

    Returns:
        QueryResponse with 'answer' and 'sources'
    """

    if not request.prompt or not request.prompt.strip():
        raise HTTPException(status_code=400, detail="Prompt cannot be empty")

    try:
        print(f"\n{'='*70}")
        print(f"🌾 Processing Query")
        print(f"{'='*70}")
        print(f"Question: {request.prompt}\n")

        # Retrieve source documents separately for metadata
        source_documents = retriever.invoke(request.prompt)

        # Run the LCEL chain
        answer = chain.invoke(request.prompt)

        # Format sources for output
        sources = []
        for i, doc in enumerate(source_documents, 1):
            source_text = doc.page_content[:200] + "..." if len(doc.page_content) > 200 else doc.page_content
            metadata = doc.metadata if hasattr(doc, "metadata") else {}
            sources.append({
                "chunk_id": i,
                "content": source_text,
                "metadata": metadata
            })

        print(f"\n{'='*70}")
        print(f"✅ Answer Generated")
        print(f"Sources: {len(sources)} chunks retrieved")
        print(f"{'='*70}\n")

        return QueryResponse(
            answer=answer,
            sources=[json.dumps(s, ensure_ascii=False) for s in sources],
            success=True
        )

    except Exception as e:
        print(f"\n❌ Error processing query: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error processing query: {str(e)}"
        )


# ============================================================================
# INFO ENDPOINT
# ============================================================================

@app.get("/info")
async def get_info():
    """Get information about the RAG system configuration."""
    return {
        "service": "Agritech RAG Microservice",
        "version": "1.0.0",
        "configuration": {
            "chroma_db_path": CHROMA_DB_PATH,
            "collection_name": COLLECTION_NAME,
            "embedding_model": EMBEDDING_MODEL,
            "ollama_base_url": OLLAMA_BASE_URL,
            "ollama_model": OLLAMA_MODEL,
            "retriever_k": RETRIEVER_K
        },
        "endpoints": {
            "health": "/health",
            "info": "/info",
            "process_query": "/process-ai"
        }
    }


# ============================================================================
# ENTRYPOINT
# ============================================================================

if __name__ == "__main__":
    import uvicorn

    print("\n" + "="*70)
    print("🌾 AGRITECH RAG MICROSERVICE")
    print("="*70)
    print("\n📚 Documentation: http://0.0.0.0:8001/docs")
    print("🔌 Base URL: http://0.0.0.0:8001")
    print("📖 Query endpoint: POST /process-ai\n")

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8001,
        log_level="info"
    )