from langchain_core.documents import Document

from data_ingestion import chunk_documents, clean_pages


def page(text, source="a.pdf"):
    return Document(page_content=text, metadata={"source": source})


def test_clean_pages_drops_duplicates_and_reports_scanned_pdfs(capsys):
    kept = clean_pages([page("Red rot"), page("Red  rot\n"), page("Smut"), page(" ", "scan.pdf")])
    assert [p.page_content for p in kept] == ["Red rot", "Smut"]
    assert "scan.pdf" in capsys.readouterr().out


def test_chunks_do_not_mix_entries_and_keep_the_entry_name():
    text = (
        "4 Stalk borer Chilo auricillus\n" + "Larvae bore into the canes.\n" * 6
        + "5 Top borer Scirpophaga excerptalis\n" + "Larvae bore into the midrib.\n" * 20
        + "Apply Carbofuran 33 kg.\n"
    )
    chunks = [c.page_content for c in chunk_documents([page(text)], chunk_size=300, chunk_overlap=50)]
    assert not any("Stalk borer" in c and "Top borer" in c for c in chunks)
    dose = next(c for c in chunks if "Carbofuran" in c)
    assert dose.startswith("Top borer Scirpophaga excerptalis: ")


def test_short_numbered_rows_stay_together():
    table = "State Irrigations\n1 Punjab 13\n2 Haryana 13\n3 Rajasthan 16\n"
    chunks = chunk_documents([page(table)])
    assert len(chunks) == 1 and "Rajasthan 16" in chunks[0].page_content
