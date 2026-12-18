# Agritech: question answering over sugarcane farming guides

A local RAG (retrieval-augmented generation) service that answers sugarcane
farming questions, with a focus on Uttar Pradesh, from Indian government and
research-institute PDFs, and returns the source passages with every answer. The
guides cover all of India, so answers can also include advice for other states.
Everything runs on your own machine: no API keys and no per-query cost.

**Stack:** Python, LangChain, ChromaDB, sentence-transformers, Ollama, FastAPI

## Architecture

```mermaid
flowchart TB
    subgraph ING["Ingestion Pipeline · one-time setup"]
        direction LR
        PDF[Agricultural PDFs<br/>agri_data/*.pdf] --> LOAD[PyPDF Loader<br/>drop duplicate pages]
        LOAD --> SPLIT[Text Splitter<br/>by table entry, 1000 / 200]
        SPLIT --> EMB[HuggingFace Embeddings<br/>multilingual-e5-small]
    end

    EMB -->|store vectors| CHROMA[(ChromaDB<br/>Vector Store)]

    subgraph QRY["Query Pipeline · runtime"]
        direction LR
        Q([Farmer's Question]) --> API[FastAPI<br/>/process-ai]
        API -->|semantic search| CHROMA
        CHROMA -->|top 40 chunks| RERANK[Cross-encoder<br/>re-ranking]
        RERANK -->|top 4 pages| CHAIN[LangChain LCEL<br/>context + prompt]
        CHAIN --> LLM[Ollama · qwen3:8b<br/>local LLM]
        LLM --> RESP([Answer + Source Chunks])
    end

    classDef io fill:#2d6a4f,color:#ffffff,stroke:#1b4332,stroke-width:2px;
    classDef proc fill:#e9f5ee,color:#1b4332,stroke:#52b788,stroke-width:1.5px;
    classDef store fill:#e76f51,color:#ffffff,stroke:#c1432a,stroke-width:2px;
    classDef ai fill:#5a4fcf,color:#ffffff,stroke:#3d34a3,stroke-width:2px;
    class Q,RESP io;
    class PDF,LOAD,SPLIT,API proc;
    class EMB,RERANK,CHAIN,LLM ai;
    class CHROMA store;
    style ING fill:#f8fbf9,stroke:#b7e4c7,stroke-width:1px;
    style QRY fill:#f5f3ff,stroke:#c9c2f5,stroke-width:1px;
```

| File | Role |
|---|---|
| `data_ingestion.py` | Loads PDFs, drops empty and duplicate pages, chunks, embeds, stores in ChromaDB |
| `retrieval.py` | Embedding model, index checks, vector search and re-ranking |
| `api.py` | FastAPI service: one retrieval per question, grounded prompt, sources in the response |
| `config.py` | Settings, read from environment variables or `.env` |
| `eval/` | Retrieval evaluation (40 questions, 20 of them also in Hindi) and an answer check |

## Setup

Requires Python 3.10+ and [Ollama](https://ollama.com).

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
ollama pull qwen3:8b             # 5.2 GB

python data_ingestion.py          # build the index (first run downloads the models)
python api.py                     # serve on http://localhost:8001
```

Stop the API before re-running ingestion. Defaults work as they are; to change a
setting, copy `.env.example` to `.env`.

## Example

```bash
curl -X POST http://localhost:8001/process-ai \
  -H "Content-Type: application/json" \
  -d '{"prompt": "How do I correct zinc deficiency in sugarcane?"}'
```

Response from `qwen3:8b` (second of four sources shown, metadata shortened):

```json
{
  "answer": "Soil: Zinc Sulphate 25 kg/ha  \nFoliar spray: 5 kg zinc sulphate + 2.5 kg lime in 1000 L of water/ha",
  "sources": [
    {
      "chunk_id": 2,
      "content": "Glimpses of Sugarcane Cultivation ... Page 62 \n \nZinc \n \nSymptoms: \nI. Green and yellowing of leaf blade ...",
      "metadata": {
        "source": "agri_data/636988050947079153_GlimpsesofSugarcaneCultivation_2020.pdf",
        "page_label": "62"
      }
    }
  ],
  "success": true
}
```

This one matches page 62 of the guide. Not every answer does (see
[Answer accuracy](#answer-accuracy)), so check the sources before acting on a dose.

Answers are in English only; questions in Hindi (Devanagari) get a 400. Answers are
limited to 400 tokens and 60 seconds (504 after that).

Other endpoints: `GET /health` (503 if Ollama is down or the model is missing),
`GET /info`, and interactive docs at `/docs`.

## Retrieval results

Each test question is mapped to the PDF pages that answer it. recall@4 is the share
of questions where at least one of those pages is in the top 4; MRR also rewards
ranking it higher. EN and HI are the same 20 questions in English and Hindi, and
were used to choose the setup. New is 20 other English questions, mostly about
pests and diseases, that were not.

| Retrieval | EN recall@4 | EN MRR | HI recall@4 | HI MRR | New recall@4 | New MRR |
|---|---|---|---|---|---|---|
| all-MiniLM-L6-v2 (English-only) | 95% | 0.77 | 0% | 0.00 | 95% | 0.77 |
| all-MiniLM-L6-v2 + re-ranking | 100% | 0.89 | 0% | 0.00 | 90% | 0.78 |
| multilingual MiniLM-L12 | 70% | 0.59 | 40% | 0.24 | 65% | 0.44 |
| multilingual MiniLM-L12 + re-ranking | 90% | 0.78 | 60% | 0.55 | 85% | 0.73 |
| multilingual-e5-small | 95% | 0.88 | 60% | 0.36 | 90% | 0.75 |
| **multilingual-e5-small + re-ranking (default)** | **95%** | **0.88** | **75%** | **0.64** | **90%** | **0.79** |

Reproduce with `python eval/evaluate.py`. With 20 questions, one question is worth
5 points, so small differences are not meaningful.

Chunks are split at numbered table entries, and an entry's name is repeated on its
later chunks. With fixed-size chunks, the treatment for top borer sat in a chunk
that never named the pest, and search missed it.

## Answer accuracy

Ten answers per model, checked against the guides:

| Model | Correct | Partly correct | Wrong |
|---|---|---|---|
| `qwen3:8b` (default) | 8 | 1 | 1 |
| `phi3.5` | 4 | 4 | 2 |

These ten questions are no longer unseen: the table-entry split above was made after
both models got one of them, top borer control, wrong. Before it, `qwen3:8b` had 7
correct and `phi3.5` had 4. Both still get setts per hectare in Uttar Pradesh wrong:
the right page is not retrieved, and instead of saying so, they answer from another
page. Every answer and verdict is
in [eval/answer_check.md](eval/answer_check.md). `phi3.5` is a smaller
download (2.2 GB); to use it, pull it and set `OLLAMA_MODEL="phi3.5"`.

## Limitations

- **Do not rely on the answers alone.** The model can still mix up neighbouring
  table entries. For scale insects, for example, it adds a spray that the guide
  lists for white flies. Treat this as a way to find the right page, not as
  farming advice.
- **No Hindi answers.** Retrieval works for about three quarters of the Hindi test
  questions, but the Hindi answers had mistakes in spot checks with both models,
  so the API declines them. Hindi typed in Latin letters is not detected.
- **Page numbers can be one too low for the ICAR-SBI book.** Its pages store the
  text of the whole two-page spread, so the cited page may be the one before.
- **Scanned PDFs are skipped.** `IISR-tmsme.pdf` has no text layer and needs OCR
  before it can be searched.
- **No authentication or rate limiting.** The API listens on all interfaces by
  default; set `API_HOST="127.0.0.1"` to keep it local.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

The tests use a fake retriever and LLM, so they need neither Ollama nor an index.

## Data sources

The PDFs in `agri_data/` are public documents that belong to their publishers and
are not covered by this repository's license:

- *Glimpses of Sugarcane Cultivation* (2020), Directorate of Sugarcane Development, Government of India, Lucknow
- *ICAR-SBI Technologies for Commercialization* (2025), ICAR Sugarcane Breeding Institute, Coimbatore
- *Vegetables intercropping with autumn planted sugarcane*, S. N. Singh et al., ICAR Indian Institute of Sugarcane Research, Lucknow (*Indian Farming*, January 2018)
- *IPM Package of Practices for Management of Sugarcane Leaf hopper/Pyrilla*, CIPM
- *IISR Tractor Mounted Sugarcane Multipurpose Equipment: A Success Story*, AICRP on Farm Implements and Machinery, ICAR Central Institute of Agricultural Engineering, Bhopal (scanned)

## License

Code: [MIT](LICENSE). Author: [Vishal Gupta](https://github.com/vishalgupta-git)
