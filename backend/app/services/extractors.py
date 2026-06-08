from __future__ import annotations

from pathlib import Path
from bs4 import BeautifulSoup
from docx import Document as DocxDocument
from pypdf import PdfReader


class UnsupportedFileType(ValueError):
    pass


def extract_text(path: str, mime_type: str | None, file_name: str | None) -> str:
    file_path = Path(path)
    suffix = file_path.suffix.lower()
    mime = (mime_type or "").lower()
    name = (file_name or file_path.name).lower()

    if suffix == ".pdf" or "pdf" in mime or name.endswith(".pdf"):
        return extract_pdf(file_path)

    if suffix in {".txt", ".md", ".markdown", ".csv", ".log"} or mime.startswith("text/"):
        return read_text(file_path)

    if suffix in {".html", ".htm"} or "html" in mime:
        html = read_text(file_path)
        return BeautifulSoup(html, "html.parser").get_text("\n")

    if suffix == ".docx" or name.endswith(".docx"):
        return extract_docx(file_path)

    raise UnsupportedFileType(f"Unsupported file type: {mime_type or suffix or file_name}")


def read_text(path: Path) -> str:
    for encoding in ("utf-8", "utf-16", "latin-1"):
        try:
            return path.read_text(encoding=encoding)
        except UnicodeDecodeError:
            continue
    return path.read_text(errors="ignore")


def extract_pdf(path: Path) -> str:
    reader = PdfReader(str(path))
    pages: list[str] = []
    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        if text.strip():
            pages.append(f"Page {i + 1}\n{text}")
    return "\n\n".join(pages)


def extract_docx(path: Path) -> str:
    doc = DocxDocument(str(path))
    paragraphs = [paragraph.text for paragraph in doc.paragraphs if paragraph.text.strip()]
    return "\n".join(paragraphs)
