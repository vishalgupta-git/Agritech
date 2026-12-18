"""
Local RAG Microservice for Agritech
FastAPI application that processes farmer queries using ChromaDB + Ollama
"""

import logging
import re
import time
from contextlib import asynccontextmanager
from typing import Any, Dict, List

import httpx
import ollama
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from langchain_core.prompts import PromptTemplate
from langchain_ollama import ChatOllama
from pydantic import BaseModel, Field

import config
from retrieval import Retriever, open_vector_store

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

retriever = None
answer_chain = None


PROMPT_TEMPLATE = PromptTemplate(
    input_variables=["context", "question"],
    template="""Answer a sugarcane farmer's question using the passages below, which come from farming guides.

RULES:
- Every fact, number, dose and date must be stated in the passages. Add nothing from your own knowledge.
- Keep numbers and units exactly as written.
- A passage may cover several diseases, pests, nutrients or states. Use only the lines about the one the farmer asks about, and ignore the rest.
- If the passages don't answer the question, reply only: "I don't have information about this in my knowledge base."
- Answer in English, in short simple sentences or a short list. No introduction, and no extra advice.

PASSAGES:
{context}

QUESTION: {question}

ANSWER:""",
)

DEVANAGARI = re.compile(r"[\u0900-\u097F]")
ENGLISH_ONLY = (
    "Answers are only available in English for now. Please ask in English. / "
    "अभी उत्तर केवल अंग्रेज़ी में उपलब्ध हैं। कृपया अंग्रेज़ी में पूछें।"
)


def format_docs(docs) -> str:
    """Give the LLM the full page behind each chunk, each page once.

    A chunk can start in the middle of a table, after the name of the disease it
    describes, and the LLM would then attribute it to a neighbouring entry.
    """
    pages = dict.fromkeys(doc.metadata["page_text"] for doc in docs)
    return "\n\n".join(f"[Passage {i}]\n{text}" for i, text in enumerate(pages, 1))


def generate_answer(question: str, docs: list) -> str:
    """Run the LLM, stopping at LLM_TIMEOUT seconds or LLM_MAX_TOKENS tokens."""
    # The HTTP client's timeout only covers gaps between tokens, so the total
    # time is checked here. Leaving the loop also makes Ollama stop generating.
    deadline = time.monotonic() + config.LLM_TIMEOUT
    parts, done_reason = [], None
    for chunk in answer_chain.stream({"context": format_docs(docs), "question": question}):
        parts.append(chunk.content)
        done_reason = chunk.response_metadata.get("done_reason", done_reason)
        if time.monotonic() > deadline:
            raise TimeoutError(f"No complete answer after {config.LLM_TIMEOUT:g}s")

    answer = "".join(parts).strip()
    if done_reason == "length":
        # Drop the unfinished last sentence: half a dose is worse than none.
        complete = re.match(r".*(?:[.!?](?=\s)|\n)", answer, re.DOTALL)
        answer = (complete.group().strip() if complete else "") + "\n\n(Answer cut short.)"
    return answer.strip()


def ollama_ready() -> bool:
    """Check that Ollama responds and has the configured model."""
    try:
        models = ollama.Client(host=config.OLLAMA_BASE_URL, timeout=3).list().models
    except Exception as e:
        logger.warning("Ollama check failed: %s", e)
        return False
    wanted = config.OLLAMA_MODEL if ":" in config.OLLAMA_MODEL else f"{config.OLLAMA_MODEL}:latest"
    return wanted in {m.model for m in models}


def initialize_components():
    """Initialize all RAG components on startup."""
    global retriever, answer_chain

    logger.info("Initializing RAG components...")

    logger.info("Opening ChromaDB at %s (embeddings: %s)", config.CHROMA_DB_PATH, config.EMBEDDING_MODEL)
    vector_store = open_vector_store()

    logger.info("Setting up retriever (k=%d, reranker: %s)", config.RETRIEVER_K, config.RERANKER_MODEL or "off")
    retriever = Retriever(vector_store)

    logger.info("Connecting to Ollama at %s (model: %s)", config.OLLAMA_BASE_URL, config.OLLAMA_MODEL)
    llm = ChatOllama(
        base_url=config.OLLAMA_BASE_URL,
        model=config.OLLAMA_MODEL,
        temperature=0,  # stick to the retrieved text
        reasoning=False,  # hidden reasoning would use up the token limit
        num_ctx=config.LLM_NUM_CTX,
        num_predict=config.LLM_MAX_TOKENS,
        client_kwargs={"timeout": config.LLM_TIMEOUT},
    )

    # The chain takes pre-retrieved context so retrieval happens exactly once
    # per query and the reported sources match what the LLM actually saw.
    answer_chain = PROMPT_TEMPLATE | llm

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
def health_check():
    """Report 200 if questions can be answered, 503 if not."""
    components = {
        "retriever": retriever is not None,
        "ollama": ollama_ready(),
    }
    healthy = all(components.values())
    return JSONResponse(
        status_code=200 if healthy else 503,
        content={
            "status": "healthy" if healthy else "unavailable",
            "service": "Agritech RAG Microservice",
            "components": components,
        },
    )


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
    if DEVANAGARI.search(prompt):
        raise HTTPException(status_code=400, detail=ENGLISH_ONLY)

    try:
        logger.info("Processing query: %s", prompt)

        # Retrieve once; the same chunks feed the prompt and the response.
        source_documents = retriever.invoke(prompt)
        answer = generate_answer(prompt, source_documents)

        sources = [
            SourceChunk(
                chunk_id=i,
                content=(
                    doc.page_content[:200] + "..."
                    if len(doc.page_content) > 200
                    else doc.page_content
                ),
                metadata={k: v for k, v in doc.metadata.items() if k != "page_text"},
            )
            for i, doc in enumerate(source_documents, 1)
        ]

        logger.info("Answer generated (%d source chunks)", len(sources))
        return QueryResponse(answer=answer, sources=sources, success=True)

    except (TimeoutError, httpx.TimeoutException):
        logger.exception("LLM timed out")
        raise HTTPException(status_code=504, detail="The answer took too long. Please try again.")
    except (ConnectionError, httpx.ConnectError):
        logger.exception("Cannot reach Ollama")
        raise HTTPException(status_code=503, detail="The language model is not available right now")
    except Exception:
        # Details stay in the server log; the client gets a generic message.
        logger.exception("Error processing query")
        raise HTTPException(status_code=500, detail="Could not process the query")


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
            "reranker_model": config.RERANKER_MODEL or None,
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
