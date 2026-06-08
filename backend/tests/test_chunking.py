from app.services.chunking import chunk_text


def test_chunk_text_produces_chunks():
    text = "This is a sentence. " * 500
    chunks = chunk_text(text, chunk_size=120, overlap=20)
    assert len(chunks) > 1
    assert all(chunk.content for chunk in chunks)
    assert chunks[0].index == 0
