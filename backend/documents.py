# -*- coding: utf-8 -*-
"""资料解析、切块与存取。"""
import io
import hashlib
import re
import sqlite3
from datetime import datetime
from pathlib import Path

from . import retrieval

ALLOWED_EXTS = {".txt", ".md", ".pdf", ".docx", ".pptx"}
CHUNK_SIZE = 500
CHUNK_OVERLAP = 80
# 章节/小节标题（出现在行首）：Markdown # 标题、第X章、一、二、 或编号标题
HEADING_START = re.compile(
    r"\n(?=(?:#{1,6}\s+\S|第[一二三四五六七八九十百0-9]+[章节讲部分]|[一二三四五六七八九十]+、\s*\S))"
)


class DocumentError(ValueError):
    pass


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def extract_text(filename: str, data: bytes) -> str:
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTS:
        raise DocumentError("不支持的文件类型，仅支持 .txt / .md / .pdf / .docx / .pptx")
    if ext in (".txt", ".md"):
        for enc in ("utf-8-sig", "utf-8", "gb18030"):
            try:
                return data.decode(enc)
            except UnicodeDecodeError:
                continue
        raise DocumentError("文本文件编码无法识别")
    if ext == ".docx":
        import docx  # python-docx
        try:
            d = docx.Document(io.BytesIO(data))
        except Exception as e:  # noqa: BLE001
            raise DocumentError(f"docx 解析失败：{e}") from e
        parts = [p.text for p in d.paragraphs if p.text.strip()]
        for t in d.tables:
            for row in t.rows:
                cells = [c.text.strip() for c in row.cells]
                if any(cells):
                    parts.append(" | ".join(cells))
        return "\n".join(parts)
    if ext == ".pptx":
        from pptx import Presentation
        try:
            prs = Presentation(io.BytesIO(data))
        except Exception as e:  # noqa: BLE001
            raise DocumentError(f"pptx 解析失败：{e}") from e
        parts = []
        for slide in prs.slides:
            for shape in slide.shapes:
                if getattr(shape, "has_text_frame", False):
                    t = shape.text_frame.text.strip()
                    if t:
                        parts.append(t)
                if getattr(shape, "has_table", False):
                    for row in shape.table.rows:
                        cells = [c.text.strip() for c in row.cells]
                        if any(cells):
                            parts.append(" | ".join(cells))
        text = "\n".join(parts)
        if not text.strip():
            raise DocumentError("未从 PPT 中提取到文字")
        return text
    # pdf
    from pypdf import PdfReader
    try:
        reader = PdfReader(io.BytesIO(data))
        pages = [(pg.extract_text() or "") for pg in reader.pages]
    except Exception as e:  # noqa: BLE001
        raise DocumentError(f"PDF 解析失败：{e}") from e
    text = "\n".join(pages)
    if not text.strip():
        raise DocumentError("未从 PDF 中提取到文字，可能是扫描版 PDF（本程序不支持 OCR）")
    return text


def clean_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t\u3000]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n", text)
    return text.strip()


def chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """按标题/段落边界切块：优先在章节标题前断开，其次在句末/换行处断开，相邻块保留 overlap 字重叠。"""
    text = clean_text(text)
    if not text:
        return []
    if len(text) <= size:
        return [text]
    chunks: list[str] = []
    n = len(text)
    pos = 0
    while pos < n:
        end = min(pos + size, n)
        if end < n:
            # 1) 标题边界优先：在后半段出现新标题时，切在标题之前
            heading_cut = -1
            for m in HEADING_START.finditer(text[pos:end]):
                if m.start() >= size // 2:
                    heading_cut = m.start()
            if heading_cut >= size // 2:
                end = pos + heading_cut + 1  # 换行归入上一块，下一块从标题开始
            else:
                window = text[pos:end]
                cut = max(window.rfind("。"), window.rfind("！"), window.rfind("？"),
                          window.rfind("；"), window.rfind("\n"))
                if cut >= size // 2:
                    end = pos + cut + 1
        piece = text[pos:end].strip()
        if piece:
            chunks.append(piece)
        if end >= n:
            break
        pos = max(end - overlap, pos + 1)
    return chunks


def add_document(conn: sqlite3.Connection, filename: str, data: bytes,
                 title: str | None = None, course: str = "", allow_duplicate: bool = False) -> dict:
    text = extract_text(filename, data)
    chunks = chunk_text(text)
    if not chunks:
        raise DocumentError("文件内容为空，未生成任何片段")
    ext = Path(filename).suffix.lower().lstrip(".")
    doc_title = (title or "").strip() or Path(filename).stem
    digest = hashlib.sha256(data).hexdigest()
    if not allow_duplicate:
        existing = find_document_by_hash(conn, digest) or find_document_by_title(conn, doc_title)
        if existing:
            raise DocumentError(f"资料《{existing['title']}》已存在，无需重复上传")
    cur = conn.execute(
        "INSERT INTO documents(title, course, filetype, size, chunk_count, hash, raw_text, created_at) VALUES (?,?,?,?,?,?,?,?)",
        (doc_title, (course or "").strip(), ext, len(data), len(chunks), digest, clean_text(text), now()),
    )
    doc_id = cur.lastrowid
    _insert_chunks(conn, doc_id, chunks)
    conn.commit()
    return get_document(conn, doc_id)


def _insert_chunks(conn: sqlite3.Connection, doc_id: int, chunks: list[str]) -> None:
    for seq, piece in enumerate(chunks):
        c = conn.execute("INSERT INTO chunks(document_id, seq, text) VALUES (?,?,?)", (doc_id, seq, piece))
        conn.execute("INSERT INTO chunks_fts(rowid, tokens) VALUES (?, ?)",
                     (c.lastrowid, retrieval.index_chunk_tokens(piece)))


def _doc_row(r: sqlite3.Row, keep_raw: bool = False) -> dict:
    d = {k: r[k] for k in r.keys()}
    if not keep_raw:
        d.pop("raw_text", None)
    return d


def get_document(conn: sqlite3.Connection, doc_id: int, keep_raw: bool = False) -> dict | None:
    r = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
    return _doc_row(r, keep_raw) if r else None


def list_documents(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute("SELECT * FROM documents ORDER BY id DESC").fetchall()
    return [_doc_row(r) for r in rows]


def find_document_by_title(conn: sqlite3.Connection, title: str) -> dict | None:
    r = conn.execute("SELECT * FROM documents WHERE title = ?", (title,)).fetchone()
    return _doc_row(r) if r else None


def find_document_by_hash(conn: sqlite3.Connection, digest: str) -> dict | None:
    r = conn.execute("SELECT * FROM documents WHERE hash = ? AND hash != ''", (digest,)).fetchone()
    return _doc_row(r) if r else None


def get_document_chunks(conn: sqlite3.Connection, doc_id: int) -> list[dict]:
    rows = conn.execute("SELECT id, seq, text FROM chunks WHERE document_id = ? ORDER BY seq", (doc_id,)).fetchall()
    return [{"id": r["id"], "seq": r["seq"], "text": r["text"]} for r in rows]


def reindex_document(conn: sqlite3.Connection, doc_id: int) -> dict | None:
    """用保存的原文按当前切块规则重建该资料的片段与全文索引。"""
    doc = get_document(conn, doc_id, keep_raw=True)
    if not doc:
        return None
    raw = doc.get("raw_text") or ""
    if not raw.strip():
        rows = conn.execute("SELECT text FROM chunks WHERE document_id = ? ORDER BY seq", (doc_id,)).fetchall()
        raw = "\n".join(r["text"] for r in rows)
    chunks = chunk_text(raw)
    if not chunks:
        raise DocumentError("资料内容为空，无法重建索引")
    for r in conn.execute("SELECT id FROM chunks WHERE document_id = ?", (doc_id,)).fetchall():
        conn.execute("DELETE FROM chunks_fts WHERE rowid = ?", (r["id"],))
    conn.execute("DELETE FROM chunks WHERE document_id = ?", (doc_id,))
    _insert_chunks(conn, doc_id, chunks)
    conn.execute("UPDATE documents SET chunk_count = ?, raw_text = ? WHERE id = ?", (len(chunks), clean_text(raw), doc_id))
    conn.commit()
    return get_document(conn, doc_id)


def delete_document(conn: sqlite3.Connection, doc_id: int) -> bool:
    if not get_document(conn, doc_id):
        return False
    chunk_ids = [r["id"] for r in conn.execute("SELECT id FROM chunks WHERE document_id = ?", (doc_id,))]
    for cid in chunk_ids:
        conn.execute("DELETE FROM chunks_fts WHERE rowid = ?", (cid,))
    quiz_ids = [r["id"] for r in conn.execute("SELECT id FROM quizzes WHERE document_id = ?", (doc_id,))]
    for qid in quiz_ids:
        qids = [r["id"] for r in conn.execute("SELECT id FROM questions WHERE quiz_id = ?", (qid,))]
        for qq in qids:
            conn.execute("DELETE FROM attempts WHERE question_id = ?", (qq,))
            conn.execute("DELETE FROM wrong_questions WHERE question_id = ?", (qq,))
        conn.execute("DELETE FROM questions WHERE quiz_id = ?", (qid,))
        conn.execute("DELETE FROM quizzes WHERE id = ?", (qid,))
    conn.execute("DELETE FROM chunks WHERE document_id = ?", (doc_id,))
    conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
    conn.commit()
    return True
