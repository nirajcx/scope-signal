"""Document text extraction and structure-aware chunking for evidence files."""

from __future__ import annotations

import io
import re
from dataclasses import dataclass
from pathlib import PurePath
from typing import Any

from docx import Document as DocxDocument
from openpyxl import load_workbook
from PIL import Image
from pypdf import PdfReader


@dataclass(frozen=True)
class TextChunk:
    index: int
    content: str
    embed_text: str
    metadata: dict[str, Any]


def extract_text(filename: str, content: bytes) -> list[tuple[str, dict[str, Any]]]:
    """Extract readable text sections with metadata from an uploaded evidence file."""
    ext = PurePath(filename).suffix.lower()
    if ext in {".txt", ".csv", ".md"}:
        text = content.decode("utf-8", errors="replace").strip()
        return [(text, {"kind": ext.lstrip(".")})] if text else []

    if ext == ".pdf":
        reader = PdfReader(io.BytesIO(content))
        sections: list[tuple[str, dict[str, Any]]] = []
        for idx, page in enumerate(reader.pages):
            page_text = (page.extract_text() or "").strip()
            if page_text:
                sections.append((page_text, {"kind": "pdf", "page": idx + 1}))
        if not sections:
            sections.append(
                (
                    f"Scanned PDF file '{filename}' ({len(reader.pages)} pages, no embedded text).",
                    {"kind": "pdf-scan", "pages": len(reader.pages)},
                )
            )
        return sections

    if ext == ".docx":
        doc = DocxDocument(io.BytesIO(content))
        parts = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                cells = [c.text.strip() for c in row.cells if c.text.strip()]
                if cells:
                    parts.append(" | ".join(cells))
        joined = "\n\n".join(parts).strip()
        return [(joined, {"kind": "docx"})] if joined else []

    if ext in {".xlsx", ".xls"}:
        if ext == ".xlsx":
            wb = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
            sections = []
            for sheet in wb.sheetnames:
                ws = wb[sheet]
                rows: list[str] = []
                for row in ws.iter_rows(values_only=True):
                    vals = [
                        str(v).strip() for v in row if v is not None and str(v).strip()
                    ]
                    if vals:
                        rows.append(" | ".join(vals))
                if rows:
                    sections.append(("\n".join(rows), {"kind": "xlsx", "sheet": sheet}))
            wb.close()
            return sections
        return [(f"Spreadsheet file '{filename}'.", {"kind": "xls"})]

    if ext in {".png", ".jpg", ".jpeg", ".webp", ".gif", ".tif", ".tiff"}:
        try:
            with Image.open(io.BytesIO(content)) as img:
                w, h = img.size
                fmt = img.format or ext.lstrip(".").upper()
            desc = f"Image file '{filename}' ({fmt}, {w}x{h}px)."
            return [(desc, {"kind": "image", "width": w, "height": h, "format": fmt})]
        except OSError:
            return [(f"Image file '{filename}'.", {"kind": "image"})]

    return [(f"Uploaded file '{filename}'.", {"kind": ext.lstrip(".") or "file"})]


def _split_long_block(text: str, max_chars: int, overlap: int) -> list[str]:
    if len(text) <= max_chars:
        return [text]
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(len(text), start + max_chars)
        if end < len(text):
            split_at = max(text.rfind("\n", start, end), text.rfind(". ", start, end))
            if split_at > start + max_chars // 2:
                end = split_at + 1
        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return chunks


def chunk_sections(
    sections: list[tuple[str, dict[str, Any]]],
    filename: str,
    max_chars: int = 1200,
    overlap: int = 160,
) -> list[TextChunk]:
    """Split extracted sections into clause/paragraph-aware overlapping chunks."""
    results: list[TextChunk] = []
    idx = 0
    for raw_text, meta in sections:
        normalized = re.sub(r"[ \t]+", " ", raw_text).strip()
        if not normalized:
            continue
        paragraphs = [p.strip() for p in re.split(r"\n{2,}", normalized) if p.strip()]
        buffer = ""
        for para in paragraphs:
            candidate = f"{buffer}\n\n{para}".strip() if buffer else para
            if len(candidate) <= max_chars:
                buffer = candidate
                continue
            if buffer:
                for piece in _split_long_block(buffer, max_chars, overlap):
                    results.append(_make_chunk(idx, piece, filename, meta))
                    idx += 1
                buffer = ""
            if len(para) > max_chars:
                for piece in _split_long_block(para, max_chars, overlap):
                    results.append(_make_chunk(idx, piece, filename, meta))
                    idx += 1
            else:
                buffer = para
        if buffer:
            for piece in _split_long_block(buffer, max_chars, overlap):
                results.append(_make_chunk(idx, piece, filename, meta))
                idx += 1
    return results


def _make_chunk(
    index: int, content: str, filename: str, meta: dict[str, Any]
) -> TextChunk:
    loc_parts = [f"File: {filename}"]
    if "page" in meta:
        loc_parts.append(f"Page {meta['page']}")
    if "sheet" in meta:
        loc_parts.append(f"Sheet {meta['sheet']}")
    header = " | ".join(loc_parts)
    return TextChunk(
        index=index,
        content=content,
        embed_text=f"{header}\n{content}",
        metadata=dict(meta),
    )
