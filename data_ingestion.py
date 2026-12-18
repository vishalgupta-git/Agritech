"""
Local RAG Data Ingestion Pipeline for Agritech
Loads agricultural PDFs, chunks text, generates embeddings, and stores in ChromaDB
"""

import os
import re
import shutil
from pathlib import Path

from langchain_chroma import Chroma
from langchain_community.document_loaders import PyPDFDirectoryLoader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

import config
from retrieval import load_embeddings


def load_documents(data_dir: str = config.DATA_DIR) -> list:
    """Load all PDF documents from the specified directory."""
    if not os.path.exists(data_dir):
        print(f"❌ Error: Directory '{data_dir}' not found.")
        print("Please create the directory and add PDF files to it.")
        return []

    loader = PyPDFDirectoryLoader(data_dir)
    documents = loader.load()

    if not documents:
        print(f"⚠️  No PDF files found in '{data_dir}'.")
        return []

    print(f"✅ Loaded {len(documents)} PDF pages from '{data_dir}'")
    return clean_pages(documents)


def clean_pages(pages: list) -> list:
    """Drop pages without text, and pages that repeat an earlier one.

    Some PDFs store the text of a whole two-page spread on both of its pages, so
    the same text would otherwise fill several of the top-k results. The text is
    kept under the first page of the spread. PDFs with no text at all (scans)
    are reported, as they need OCR.
    """
    kept, seen = [], set()
    for page in pages:
        text = "".join(page.page_content.split())
        if text and text not in seen:
            seen.add(text)
            # Every chunk carries its whole page, which is what the LLM reads
            page.metadata["page_text"] = page.page_content
            kept.append(page)

    with_text = {p.metadata["source"] for p in pages if p.page_content.strip()}
    for source in sorted({p.metadata["source"] for p in pages} - with_text):
        print(f"⚠️  Skipped '{source}': no extractable text (scanned PDF, needs OCR)")

    print(f"✅ Kept {len(kept)} pages ({len(pages) - len(kept)} empty or duplicate pages dropped)")
    return kept


# Start of a numbered entry, such as "5 Top borer Scirpophaga" in the pest table
ENTRY_START = re.compile(r"^(?=\d{1,2}\.?\s+[A-Z][a-z]+)", re.MULTILINE)
MIN_ENTRY_LENGTH = 100


def split_entries(text: str) -> list:
    """Split a page at its numbered entries, returning (name, text) pairs.

    Text before the first entry has no name. Very short entries, such as rows of
    a number table, stay with the text before them.
    """
    sections = []
    for part in ENTRY_START.split(text):
        if sections and len(part.strip()) < MIN_ENTRY_LENGTH:
            sections[-1][1] += part
        elif part.strip():
            name = " ".join(part.split()[1:5]) if ENTRY_START.match(part) else ""
            sections.append([name, part])
    return [tuple(section) for section in sections]


def chunk_documents(documents: list, chunk_size: int = config.CHUNK_SIZE,
                    chunk_overlap: int = config.CHUNK_OVERLAP) -> list:
    """Split pages into chunks that don't mix numbered entries.

    When an entry needs several chunks, its name is repeated on the later ones.
    Otherwise the treatment for a pest could end up in a chunk that never names it.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", " ", ""]
    )

    chunks = []
    for page in documents:
        for name, text in split_entries(page.page_content):
            for i, chunk in enumerate(splitter.split_text(text)):
                if name and i > 0:
                    chunk = f"{name}: {chunk}"
                chunks.append(Document(page_content=chunk, metadata=dict(page.metadata)))
    print(f"✅ Created {len(chunks)} text chunks (size={chunk_size}, overlap={chunk_overlap})")
    return chunks


def generate_embeddings(model_name: str = config.EMBEDDING_MODEL):
    """Initialize the HuggingFace embedding model."""
    print(f"🔄 Loading embedding model: {model_name}...")
    embeddings = load_embeddings(model_name)
    print("✅ Embedding model loaded successfully")
    return embeddings


def store_in_chromadb(chunks: list, embeddings, db_path: str = config.CHROMA_DB_PATH,
                      collection_name: str = config.COLLECTION_NAME):
    """Store chunks and embeddings in ChromaDB."""

    # Reset any existing store so re-running ingestion rebuilds cleanly
    # instead of appending duplicate chunks to the collection.
    # NOTE: stop the API server before re-ingesting — it holds this DB open.
    if os.path.exists(db_path):
        print(f"🧹 Clearing existing vector store at '{db_path}'...")
        shutil.rmtree(db_path)
    Path(db_path).mkdir(parents=True, exist_ok=True)

    print(f"🔄 Storing {len(chunks)} chunks in ChromaDB...")

    # Chroma persists automatically when persist_directory is set.
    vector_store = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        collection_name=collection_name,
        collection_metadata={"embedding_model": config.EMBEDDING_MODEL},
        persist_directory=db_path
    )

    print(f"✅ Successfully stored {len(chunks)} chunks in ChromaDB")
    print(f"📁 Database persisted at: {os.path.abspath(db_path)}")
    print(f"📚 Collection name: {collection_name}")

    return vector_store


def main():
    """Main ingestion pipeline."""
    print("\n" + "="*60)
    print("🌾 AGRITECH LOCAL RAG DATA INGESTION PIPELINE")
    print("="*60 + "\n")

    # Step 1: Load documents
    documents = load_documents()
    if not documents:
        print("\n❌ Pipeline aborted: No documents to process.")
        return

    # Step 2: Chunk documents
    chunks = chunk_documents(documents)

    # Step 3: Generate embeddings
    embeddings = generate_embeddings()

    # Step 4: Store in ChromaDB
    store_in_chromadb(chunks, embeddings)

    print("\n" + "="*60)
    print("✨ DATA INGESTION COMPLETED SUCCESSFULLY")
    print("="*60)
    print("\n📊 Summary:")
    print(f"   • Pages ingested: {len(documents)}")
    print(f"   • Text chunks created: {len(chunks)}")
    print(f"   • Embeddings generated: {len(chunks)}")
    print(f"   • Vector database: {config.CHROMA_DB_PATH}")
    print(f"   • Collection: {config.COLLECTION_NAME}")
    print("\n✅ Your RAG pipeline is ready for querying!\n")


if __name__ == "__main__":
    main()
