"""
Local RAG Microservice for Agritech
FastAPI application that processes farmer queries using ChromaDB + Ollama
"""

import logging
from contextlib import asynccontextmanager
from typing import Any, Dict, List

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from langchain_chroma import Chroma
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_ollama import OllamaLLM
from pydantic import BaseModel, Field

import config

logger = logging.getLogger("agritech")


# ============================================================================
# Pydantic models for request/response
# ============================================================================

class QueryRequest(BaseModel):
    """Input payload for the query endpoint"""
    prompt: str = Field(
        ...,
        min_length=1,
        max_length=config.MAX_PROMPT_LENGTH,
        description="The farmer's question",
    )


class SourceChunk(BaseModel):
    """A retrieved knowledge-base chunk that grounded the answer"""
    chunk_id: int
    content: str
    metadata: Dict[str, Any] = Field(default_factory=dict)


class QueryResponse(BaseModel):
    """Output payload from the query endpoint"""
    answer: str
    sources: List[SourceChunk] = Field(default_factory=list)
    success: bool = True


# ============================================================================
# GLOBAL COMPONENTS (initialized at startup)
# ============================================================================

embeddings = None
vector_store = None
retriever = None
llm = None
answer_chain = None


PROMPT_TEMPLATE = PromptTemplate(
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

ANSWER:""",
)


def format_docs(docs) -> str:
    return "\n\n".join(doc.page_content for doc in docs)


def initialize_components():
    """Initialize all RAG components on startup."""
    global embeddings, vector_store, retriever, llm, answer_chain

    logger.info("Initializing RAG components...")

    logger.info("Loading embedding model: %s", config.EMBEDDING_MODEL)
    embeddings = HuggingFaceEmbeddings(model_name=config.EMBEDDING_MODEL)

    logger.info("Connecting to ChromaDB at %s", config.CHROMA_DB_PATH)
    vector_store = Chroma(
        collection_name=config.COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=config.CHROMA_DB_PATH,
    )

    # Fail loudly if the collection is empty — otherwise every query would
    # get an unhelpful "I don't have information" answer.
    chunk_count = vector_store._collection.count()
    if chunk_count == 0:
        raise RuntimeError(
            f"ChromaDB collection '{config.COLLECTION_NAME}' at "
            f"{config.CHROMA_DB_PATH} is empty. Run data_ingestion.py first."
        )
    logger.info("Collection '%s' loaded (%d chunks)", config.COLLECTION_NAME, chunk_count)

    logger.info("Setting up retriever (k=%d)", config.RETRIEVER_K)
    retriever = vector_store.as_retriever(search_kwargs={"k": config.RETRIEVER_K})

    logger.info("Connecting to Ollama at %s (model: %s)", config.OLLAMA_BASE_URL, config.OLLAMA_MODEL)
    llm = OllamaLLM(
        base_url=config.OLLAMA_BASE_URL,
        model=config.OLLAMA_MODEL,
    )

    # The chain takes pre-retrieved context so retrieval happens exactly once
    # per query and the reported sources match what the LLM actually saw.
    answer_chain = PROMPT_TEMPLATE | llm | StrOutputParser()

    logger.info("All components initialized successfully")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize components on application startup."""
    initialize_components()
    yield


# Initialize FastAPI app
app = FastAPI(
    title="Agritech RAG Microservice",
    description="Local RAG system for sugarcane farming guidance in Uttar Pradesh",
    version="1.0.0",
    lifespan=lifespan,
)

if config.ALLOWED_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.ALLOWED_ORIGINS,
        allow_methods=["*"],
        allow_headers=["*"],
    )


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
            "chain": answer_chain is not None,
        },
    }


# ============================================================================
# MAIN QUERY ENDPOINT
# ============================================================================

@app.post("/process-ai", response_model=QueryResponse)
def process_query(request: QueryRequest) -> QueryResponse:
    """
    Process a farmer's question using the RAG pipeline.

    Defined as a sync endpoint so FastAPI runs it in a worker thread —
    the blocking LLM call must not stall the event loop.

    Args:
        request: QueryRequest with 'prompt' field containing the question

    Returns:
        QueryResponse with 'answer' and 'sources'
    """

    prompt = request.prompt.strip()
    if not prompt:
        raise HTTPException(status_code=400, detail="Prompt cannot be empty")

    try:
        logger.info("Processing query: %s", prompt)

        # Retrieve once; the same chunks feed the prompt and the response.
        source_documents = retriever.invoke(prompt)
        answer = answer_chain.invoke(
            {"context": format_docs(source_documents), "question": prompt}
        )

        sources = [
            SourceChunk(
                chunk_id=i,
                content=(
                    doc.page_content[:200] + "..."
                    if len(doc.page_content) > 200
                    else doc.page_content
                ),
                metadata=doc.metadata or {},
            )
            for i, doc in enumerate(source_documents, 1)
        ]

        logger.info("Answer generated (%d source chunks)", len(sources))
        return QueryResponse(answer=answer, sources=sources, success=True)

    except Exception as e:
        logger.exception("Error processing query")
        raise HTTPException(
            status_code=500,
            detail=f"Error processing query: {str(e)}",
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
            "chroma_db_path": config.CHROMA_DB_PATH,
            "collection_name": config.COLLECTION_NAME,
            "embedding_model": config.EMBEDDING_MODEL,
            "ollama_base_url": config.OLLAMA_BASE_URL,
            "ollama_model": config.OLLAMA_MODEL,
            "retriever_k": config.RETRIEVER_K,
        },
        "endpoints": {
            "health": "/health",
            "info": "/info",
            "process_query": "/process-ai",
        },
    }


# ============================================================================
# ENTRYPOINT
# ============================================================================

if __name__ == "__main__":
    import uvicorn

    print("\n" + "=" * 70)
    print("🌾 AGRITECH RAG MICROSERVICE")
    print("=" * 70)
    print(f"\n📚 Documentation: http://{config.API_HOST}:{config.API_PORT}/docs")
    print(f"🔌 Base URL: http://{config.API_HOST}:{config.API_PORT}")
    print("📖 Query endpoint: POST /process-ai\n")

    uvicorn.run(
        app,
        host=config.API_HOST,
        port=config.API_PORT,
        log_level="info",
    )
