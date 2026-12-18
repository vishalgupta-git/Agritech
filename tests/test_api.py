"""API tests with a fake retriever and LLM: no Ollama, models or index needed."""

import httpx
import pytest
from fastapi.testclient import TestClient
from langchain_core.documents import Document
from langchain_core.messages import AIMessageChunk

import api


PAGE = "3.2 Soil. Deep soil. Suitable soil pH is 6.5-7.5."


class FakeRetriever:
    def __init__(self):
        self.calls = []

    def invoke(self, question):
        self.calls.append(question)
        return [
            Document(page_content="Suitable soil pH is 6.5-7.5.", metadata={"source": "a.pdf", "page": 37, "page_text": PAGE}),
            Document(page_content="Deep soil.", metadata={"source": "a.pdf", "page": 37, "page_text": PAGE}),
            Document(page_content="x" * 500, metadata={"source": "b.pdf", "page": 1, "page_text": "x" * 500}),
        ]


class FakeChain:
    def __init__(self):
        self.inputs = None

    def stream(self, inputs):
        self.inputs = inputs
        yield AIMessageChunk(content="Use soil with ")
        yield AIMessageChunk(content="pH 6.5-7.5.", response_metadata={"done_reason": "stop"})


class StubChain:
    """Streams fixed chunks, or raises the given error."""

    def __init__(self, *chunks, error=None):
        self.chunks, self.error = chunks, error

    def stream(self, inputs):
        if self.error:
            raise self.error
        yield from self.chunks


@pytest.fixture
def retriever(monkeypatch):
    fake = FakeRetriever()
    monkeypatch.setattr(api, "retriever", fake)
    return fake


@pytest.fixture
def chain(monkeypatch):
    fake = FakeChain()
    monkeypatch.setattr(api, "answer_chain", fake)
    return fake


@pytest.fixture
def client(retriever, chain):
    # Not used as a context manager, so the startup code (real models) is skipped.
    return TestClient(api.app)


@pytest.mark.parametrize("ollama_up, status", [(True, 200), (False, 503)])
def test_health_depends_on_ollama(client, monkeypatch, ollama_up, status):
    monkeypatch.setattr(api, "ollama_ready", lambda: ollama_up)
    response = client.get("/health")
    assert response.status_code == status
    assert response.json()["components"] == {"retriever": True, "ollama": ollama_up}


def test_ollama_ready_is_false_when_unreachable(monkeypatch):
    monkeypatch.setattr(api.config, "OLLAMA_BASE_URL", "http://127.0.0.1:1")
    assert api.ollama_ready() is False


@pytest.mark.parametrize("prompt, status", [("", 422), ("   ", 400)])
def test_empty_prompt_is_rejected(client, retriever, prompt, status):
    assert client.post("/process-ai", json={"prompt": prompt}).status_code == status
    assert retriever.calls == []


def test_answer_comes_with_its_sources(client):
    body = client.post("/process-ai", json={"prompt": "What soil pH?"}).json()
    assert body["answer"] == "Use soil with pH 6.5-7.5."
    assert [s["metadata"]["source"] for s in body["sources"]] == ["a.pdf", "a.pdf", "b.pdf"]
    assert "page_text" not in body["sources"][0]["metadata"]
    assert body["sources"][2]["content"] == "x" * 200 + "..."


def test_llm_sees_each_full_page_once_from_a_single_retrieval(client, retriever, chain):
    client.post("/process-ai", json={"prompt": "What soil pH?"})
    assert retriever.calls == ["What soil pH?"]
    assert chain.inputs["question"] == "What soil pH?"
    assert chain.inputs["context"].count(PAGE) == 1


def test_hindi_question_is_declined(client, retriever):
    response = client.post("/process-ai", json={"prompt": "लाल सड़न रोग के लक्षण क्या हैं?"})
    assert response.status_code == 400
    assert "English" in response.json()["detail"]
    assert retriever.calls == []


def test_answer_at_the_length_limit_drops_the_unfinished_sentence(client, monkeypatch):
    chunk = AIMessageChunk(content="Apply 2.5 kg lime. Then apply 2", response_metadata={"done_reason": "length"})
    monkeypatch.setattr(api, "answer_chain", StubChain(chunk))
    body = client.post("/process-ai", json={"prompt": "How much lime?"}).json()
    assert body["answer"] == "Apply 2.5 kg lime.\n\n(Answer cut short.)"


def test_generation_stops_at_the_time_limit(client, monkeypatch):
    monkeypatch.setattr(api.config, "LLM_TIMEOUT", -1)
    assert client.post("/process-ai", json={"prompt": "What soil pH?"}).status_code == 504


@pytest.mark.parametrize("error, status", [
    (httpx.ConnectError("secret-host:11434 refused"), 503),
    (httpx.ReadTimeout("secret-host:11434 timed out"), 504),
    (RuntimeError("secret-host:11434 broke"), 500),
])
def test_failures_map_to_a_status_without_leaking_details(client, monkeypatch, error, status):
    monkeypatch.setattr(api, "answer_chain", StubChain(error=error))
    response = client.post("/process-ai", json={"prompt": "What soil pH?"})
    assert response.status_code == status
    assert "secret-host" not in response.text
