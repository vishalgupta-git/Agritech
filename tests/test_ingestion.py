from langchain_core.documents import Document

from data_ingestion import clean_pages


def page(text, source="a.pdf"):
    return Document(page_content=text, metadata={"source": source})


def test_clean_pages_drops_duplicates_and_reports_scanned_pdfs(capsys):
    kept = clean_pages([page("Red rot"), page("Red  rot\n"), page("Smut"), page(" ", "scan.pdf")])
    assert [p.page_content for p in kept] == ["Red rot", "Smut"]
    assert "scan.pdf" in capsys.readouterr().out
