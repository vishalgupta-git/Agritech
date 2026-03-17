# Local RAG Data Ingestion Setup

## Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Prepare Your Data
Create the data directory and add your PDF files:
```bash
mkdir agri_data
# Add your agricultural PDFs to the agri_data/ folder
```

### 3. Run the Ingestion Pipeline
```bash
python data_ingestion.py
```

## What the Script Does

- **Loads PDFs**: Reads all PDF files from `./agri_data`
- **Chunks Text**: Splits documents into 1000-character chunks with 200-character overlap
- **Generates Embeddings**: Uses `all-MiniLM-L6-v2` model (lightweight, runs locally)
- **Stores in ChromaDB**: Persists vectors in `./chroma_db` collection: `sugarcane_guidelines`

## Output

You'll see a detailed report:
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

## Troubleshooting

**No PDFs found?**
- Ensure the `agri_data` directory exists
- Make sure your PDF files are in the root of `agri_data/`
- Check file permissions

**Memory issues?**
- If the model download is slow, it will cache in `~/.cache/huggingface`
- For large datasets, the embedding process may take time

**ChromaDB errors?**
- Make sure `./chroma_db` directory has write permissions
- Delete the `chroma_db` folder to start fresh if needed

## Next Steps

Once ingestion is complete:
1. Query the database in your application using the `sugarcane_guidelines` collection
2. The vectors are ready for similarity searches, RAG pipelines, etc.
3. Add more PDFs to `agri_data/` and re-run the script to append new documents
