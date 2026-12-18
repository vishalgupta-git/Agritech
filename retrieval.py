"""
Embedding and retrieval code shared by ingestion, the API and the evaluation.
"""

import chromadb
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

import config


def load_embeddings(model_name: str = config.EMBEDDING_MODEL) -> HuggingFaceEmbeddings:
    """Load an embedding model, adding the text prefixes that E5 models expect."""
    if "e5" in model_name.lower():
        return HuggingFaceEmbeddings(
            model_name=model_name,
            encode_kwargs={"prompt": "passage: "},
            query_encode_kwargs={"prompt": "query: "},
        )
    return HuggingFaceEmbeddings(model_name=model_name)


def open_vector_store() -> Chroma:
    """Open the ingested collection, failing loudly if it can't be queried."""
    client = chromadb.PersistentClient(path=config.CHROMA_DB_PATH)
    names = [c.name for c in client.list_collections()]
    if config.COLLECTION_NAME not in names:
        raise RuntimeError(
            f"Collection '{config.COLLECTION_NAME}' not found in "
            f"{config.CHROMA_DB_PATH}. Run data_ingestion.py first."
        )

    collection = client.get_collection(config.COLLECTION_NAME)
    if collection.count() == 0:
        raise RuntimeError(
            f"Collection '{config.COLLECTION_NAME}' is empty. Run data_ingestion.py first."
        )

    # Different models can share a vector size, so a mismatch would not raise
    # an error by itself: it would just return irrelevant chunks.
    indexed_with = (collection.metadata or {}).get("embedding_model")
    if indexed_with != config.EMBEDDING_MODEL:
        raise RuntimeError(
            f"The index was built with embedding model '{indexed_with}' but "
            f"EMBEDDING_MODEL is '{config.EMBEDDING_MODEL}'. Re-run data_ingestion.py."
        )

    return Chroma(
        client=client,
        collection_name=config.COLLECTION_NAME,
        embedding_function=load_embeddings(),
        create_collection_if_not_exists=False,
    )


class Retriever:
    """Vector search, optionally followed by cross-encoder re-ranking.

    Returns the best chunk from each of the top k pages. The LLM reads whole
    pages, so a second chunk from the same page would only waste a slot.
    """

    def __init__(self, vector_store: Chroma, k: int = config.RETRIEVER_K,
                 reranker_model: str = config.RERANKER_MODEL,
                 fetch_k: int = config.RERANK_FETCH_K):
        self.vector_store = vector_store
        self.k = k
        self.fetch_k = max(fetch_k, k)
        self.reranker = None
        if reranker_model:
            from sentence_transformers import CrossEncoder
            self.reranker = CrossEncoder(reranker_model)

    def invoke(self, question: str) -> list:
        docs = self.vector_store.similarity_search(question, k=self.fetch_k)
        if docs and self.reranker is not None:
            scores = self.reranker.predict([(question, d.page_content) for d in docs])
            ranked = sorted(zip(scores, docs), key=lambda pair: pair[0], reverse=True)
            docs = [doc for _, doc in ranked]

        best_per_page = {}
        for doc in docs:
            page = (doc.metadata["source"], doc.metadata["page"])
            best_per_page.setdefault(page, doc)
        return list(best_per_page.values())[:self.k]
