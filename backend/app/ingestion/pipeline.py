import shutil
from pathlib import Path

from docx import Document
from fastapi import UploadFile
from pypdf import PdfReader

from app.core.config import settings
from app.db.database import get_db
from app.retrieval.search import embed_text


def normalize_upload_filename(filename: str) -> str:
    return Path(filename).name.strip() or "untitled"


async def ingest_upload(file: UploadFile) -> dict:
    filename = normalize_upload_filename(file.filename or "untitled")
    suffix = Path(filename).suffix.lower()
    if suffix not in {".pdf", ".docx", ".txt", ".md"}:
        raise ValueError("Unsupported file type. Upload PDF, DOCX, TXT, or Markdown files.")

    target = _unique_upload_path(filename)
    with target.open("wb") as output:
        shutil.copyfileobj(file.file, output)

    with get_db() as conn:
        cursor = conn.execute(
            """
            INSERT INTO documents (filename, source_type, file_path, status)
            VALUES (?, ?, ?, ?)
            """,
            (filename, suffix.replace(".", "").upper(), str(target), "processing"),
        )
        document_id = int(cursor.lastrowid)

    try:
        pages = extract_pages(target)
        chunks_to_insert = []
        for page_num, page_text in pages:
            page_chunks = chunk_text(page_text, settings.chunk_size, settings.chunk_overlap)
            for chunk in page_chunks:
                chunks_to_insert.append((page_num, chunk))
                
        if not chunks_to_insert:
            raise ValueError("No searchable text could be extracted from this document.")

        with get_db() as conn:
            for index, (page_num, chunk) in enumerate(chunks_to_insert):
                conn.execute(
                    """
                    INSERT INTO chunks (document_id, chunk_index, text, embedding, page)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (document_id, index, chunk, embed_text(chunk), page_num),
                )
            conn.execute(
                "UPDATE documents SET status = ?, chunk_count = ?, error = NULL WHERE id = ?",
                ("indexed", len(chunks_to_insert), document_id),
            )
    except Exception as exc:
        with get_db() as conn:
            conn.execute(
                "UPDATE documents SET status = ?, error = ? WHERE id = ?",
                ("failed", str(exc), document_id),
            )
        raise

    return {
        "id": document_id,
        "filename": filename,
        "source_type": suffix.replace(".", "").upper(),
        "status": "indexed",
        "chunk_count": len(chunks_to_insert),
    }


def extract_pages(path: Path) -> list[tuple[int, str]]:
    suffix = path.suffix.lower()
    if suffix in {".txt", ".md"}:
        text = path.read_text(encoding="utf-8", errors="ignore")
        return [(1, text)]
    if suffix == ".pdf":
        reader = PdfReader(str(path))
        pages = []
        for i, page in enumerate(reader.pages):
            page_text = page.extract_text() or ""
            pages.append((i + 1, page_text))
        return pages
    if suffix == ".docx":
        document = Document(str(path))
        paragraphs = [paragraph.text for paragraph in document.paragraphs if paragraph.text.strip()]
        tables = []
        for table in document.tables:
            for row in table.rows:
                tables.append(" | ".join(cell.text.strip() for cell in row.cells if cell.text.strip()))
        full_text = "\n".join(paragraphs + tables)
        return [(1, full_text)]
    raise ValueError("Unsupported file type.")


def chunk_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    normalized = " ".join(text.split())
    if not normalized:
        return []

    chunks: list[str] = []
    start = 0
    while start < len(normalized):
        end = min(start + chunk_size, len(normalized))
        chunks.append(normalized[start:end].strip())
        if end == len(normalized):
            break
        start = max(0, end - overlap)
    return chunks



def list_documents() -> list[dict]:
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT id, filename, source_type, status, chunk_count, error, created_at
            FROM documents
            ORDER BY created_at DESC
            """
        ).fetchall()
    return [dict(row) for row in rows]


def _unique_upload_path(filename: str) -> Path:
    base = settings.upload_dir / filename
    if not base.exists():
        return base
    stem = base.stem
    suffix = base.suffix
    counter = 2
    while True:
        candidate = settings.upload_dir / f"{stem}-{counter}{suffix}"
        if not candidate.exists():
            return candidate
        counter += 1
