"""
Retrieval evaluation: recall@k and MRR@k.

Each question is mapped to the PDF page(s) that answer it. questions.json (English
and Hindi) was used to choose the setup; questions_heldout.json (English) was not.
recall@k is the share of questions with at least one of those pages in the top k.
Every configuration gets its own in-memory index; ./chroma_db is not touched.

Usage: python eval/evaluate.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import chromadb
from langchain_chroma import Chroma
from langchain_community.document_loaders import PyPDFDirectoryLoader

import config
from data_ingestion import chunk_documents, clean_pages
from retrieval import Retriever, load_embeddings

K = 4
PDFS = {
    "glimpses": "636988050947079153_GlimpsesofSugarcaneCultivation_2020.pdf",
    "icar_sbi": "Book-ICAR-SBI-Technologies-for-commercialisation-2025-2.pdf",
    "intercropping": "Vegetables-intercropping-with-autumn-planted-sugarcane.pdf",
    "pyrilla": "pop_for_management_of_sugercane_pyrilla.pdf",
}
ENGLISH = "all-MiniLM-L6-v2"
MULTILINGUAL = "paraphrase-multilingual-MiniLM-L12-v2"
E5 = "intfloat/multilingual-e5-small"
RERANKER = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"

# (label, embedding model, drop duplicate pages)
INDEXES = [
    ("MiniLM-L6, duplicates kept", ENGLISH, False),
    ("MiniLM-L6", ENGLISH, True),
    ("multilingual MiniLM-L12", MULTILINGUAL, True),
    ("multilingual E5-small", E5, True),
]


def evaluate(retriever, questions, lang):
    """Return (recall@K, MRR@K, missed questions)."""
    hits, reciprocal_ranks, missed = 0, 0.0, []
    for q in questions:
        # Page numbers in questions.json start at 1; the loader's start at 0.
        gold = {(PDFS[pdf], page) for pdf, pages in q["answers"].items() for page in pages}
        found = [(Path(d.metadata["source"]).name, d.metadata["page"] + 1)
                 for d in retriever.invoke(q[lang])]
        rank = next((i for i, page in enumerate(found, 1) if page in gold), None)
        if rank:
            hits += 1
            reciprocal_ranks += 1 / rank
        else:
            missed.append(q["en"])
    return hits / len(questions), reciprocal_ranks / len(questions), missed


def main():
    questions = json.loads((ROOT / "eval" / "questions.json").read_text(encoding="utf-8"))
    heldout = json.loads((ROOT / "eval" / "questions_heldout.json").read_text(encoding="utf-8"))
    pages = PyPDFDirectoryLoader(str(ROOT / "agri_data")).load()
    chunk_sets = {
        True: chunk_documents(clean_pages(pages)),
        False: chunk_documents([p for p in pages if p.page_content.strip()]),
    }
    client = chromadb.EphemeralClient()

    rows, misses = [], []
    for i, (label, model, dedupe) in enumerate(INDEXES):
        store = Chroma.from_documents(
            chunk_sets[dedupe], load_embeddings(model),
            client=client, collection_name=f"eval_{i}",
        )
        for reranker in ("", RERANKER):
            retriever = Retriever(store, k=K, reranker_model=reranker,
                                  fetch_k=config.RERANK_FETCH_K)
            name = label + (" + re-ranking" if reranker else "")
            scores = []
            for group, qs, lang in (("en", questions, "en"), ("hi", questions, "hi"),
                                    ("new", heldout, "en")):
                recall, mrr, missed = evaluate(retriever, qs, lang)
                scores += [f"{recall:.0%}", f"{mrr:.2f}"]
                misses.append((name, group, missed))
            rows.append((name, *scores))

    print(f"\n{len(questions)} questions, {len(heldout)} new questions, k={K}\n")
    print(f"| Retrieval | EN recall@{K} | EN MRR | HI recall@{K} | HI MRR | New recall@{K} | New MRR |")
    print("|---|---|---|---|---|---|---|")
    for row in rows:
        print("| " + " | ".join(row) + " |")

    print("\nMissed questions:")
    for name, group, missed in misses:
        print(f"- {name} [{group}]: " + ("; ".join(missed) or "none"))


if __name__ == "__main__":
    main()
