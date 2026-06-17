"""
Local RAG Data Ingestion Pipeline for Agritech
Loads agricultural PDFs, chunks text, generates embeddings, and stores in ChromaDB
"""

import os
import shutil
from pathlib import Path
from langchain_community.document_loaders import PyPDFDirectoryLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma


def load_documents(data_dir: str = "./agri_data") -> list:
    """Load all PDF documents from the specified directory."""
    if not os.path.exists(data_dir):
        print(f"❌ Error: Directory '{data_dir}' not found.")
        print(f"Please create the directory and add PDF files to it.")
        return []
    
    loader = PyPDFDirectoryLoader(data_dir)
    documents = loader.load()
    
    if not documents:
        print(f"⚠️  No PDF files found in '{data_dir}'.")
        return []
    
    print(f"✅ Loaded {len(documents)} PDF documents from '{data_dir}'")
    return documents


def chunk_documents(documents: list, chunk_size: int = 1000, chunk_overlap: int = 200) -> list:
    """Split documents into chunks using RecursiveCharacterTextSplitter."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", " ", ""]
    )
    
    chunks = splitter.split_documents(documents)
    print(f"✅ Created {len(chunks)} text chunks (size={chunk_size}, overlap={chunk_overlap})")
    return chunks


def generate_embeddings(model_name: str = "all-MiniLM-L6-v2"):
    """Initialize the HuggingFace embedding model."""
    print(f"🔄 Loading embedding model: {model_name}...")
    embeddings = HuggingFaceEmbeddings(model_name=model_name)
    print(f"✅ Embedding model loaded successfully")
    return embeddings


def store_in_chromadb(chunks: list, embeddings, db_path: str = "./chroma_db", 
                     collection_name: str = "sugarcane_guidelines"):
    """Store chunks and embeddings in ChromaDB."""

    # Reset any existing store so re-running ingestion rebuilds cleanly
    # instead of appending duplicate chunks to the collection.
    if os.path.exists(db_path):
        print(f"🧹 Clearing existing vector store at '{db_path}'...")
        shutil.rmtree(db_path)
    Path(db_path).mkdir(parents=True, exist_ok=True)

    print(f"🔄 Storing {len(chunks)} chunks in ChromaDB...")
    
    # Create or load ChromaDB collection
    vector_store = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        collection_name=collection_name,
        persist_directory=db_path
    )
    
    # Persist to disk
    vector_store.persist()
    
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
    documents = load_documents("./agri_data")
    if not documents:
        print("\n❌ Pipeline aborted: No documents to process.")
        return
    
    # Step 2: Chunk documents
    chunks = chunk_documents(documents, chunk_size=1000, chunk_overlap=200)
    
    # Step 3: Generate embeddings
    embeddings = generate_embeddings("all-MiniLM-L6-v2")
    
    # Step 4: Store in ChromaDB
    vector_store = store_in_chromadb(chunks, embeddings, "./chroma_db", "sugarcane_guidelines")
    
    print("\n" + "="*60)
    print("✨ DATA INGESTION COMPLETED SUCCESSFULLY")
    print("="*60)
    print(f"\n📊 Summary:")
    print(f"   • Documents loaded: {len(documents)}")
    print(f"   • Text chunks created: {len(chunks)}")
    print(f"   • Embeddings generated: {len(chunks)}")
    print(f"   • Vector database: ./chroma_db")
    print(f"   • Collection: sugarcane_guidelines")
    print("\n✅ Your RAG pipeline is ready for querying!\n")


if __name__ == "__main__":
    main()
