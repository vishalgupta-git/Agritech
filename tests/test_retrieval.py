from langchain_core.documents import Document

from retrieval import Retriever


def doc(text, page):
    return Document(page_content=text, metadata={"source": "a.pdf", "page": page})


class FakeStore:
    def similarity_search(self, question, k):
        return [doc("a", 1), doc("b", 1), doc("c", 2), doc("d", 3)][:k]


class FakeReranker:
    def predict(self, pairs):
        return [{"a": 0.1, "b": 0.9, "c": 0.5, "d": 0.7}[text] for _, text in pairs]


def test_returns_the_best_chunk_of_each_page_in_reranked_order():
    retriever = Retriever(FakeStore(), k=2, reranker_model="", fetch_k=4)
    assert [d.page_content for d in retriever.invoke("q")] == ["a", "c"]
    retriever.reranker = FakeReranker()
    assert [d.page_content for d in retriever.invoke("q")] == ["b", "d"]
