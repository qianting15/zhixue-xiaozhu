# -*- coding: utf-8 -*-
"""中文全文检索：CJK 二元切分 + FTS5 BM25。"""
import re
import sqlite3

_CJK_RUN = re.compile(r"[\u4e00-\u9fff]+")
_WORD = re.compile(r"[A-Za-z0-9]+")

# 问句中常见、但不携带检索信息的二元词
STOP_BIGRAMS = {
    "什么", "怎么", "如何", "哪些", "哪个", "哪一", "为什么", "请简", "简述",
    "解释", "说明", "介绍", "一下", "的是", "是指", "有哪", "有什", "么是",
    "请问", "可以", "是否", "关于", "以及", "这个", "那个", "这些", "那些",
}


def tokenize(text: str) -> list[str]:
    """把中英混排文本切成检索词：中文取二元词，英文数字取单词。"""
    tokens: list[str] = []
    for m in _WORD.finditer(text or ""):
        tokens.append(m.group(0).lower())
    for run in _CJK_RUN.findall(text or ""):
        if len(run) == 1:
            tokens.append(run)
        else:
            tokens.extend(run[i:i + 2] for i in range(len(run) - 1))
    return tokens


def query_tokens(question: str) -> list[str]:
    seen: list[str] = []
    for t in tokenize(question):
        if t in STOP_BIGRAMS or t in seen:
            continue
        seen.append(t)
    return seen or tokenize(question)


def index_chunk_tokens(text: str) -> str:
    return " ".join(tokenize(text))


def search(conn: sqlite3.Connection, question: str, k: int = 5) -> list[dict]:
    """按 BM25 返回最相关的 k 个片段（score 越小越相关）。"""
    qs = query_tokens(question)
    if not qs:
        return []
    match_expr = " OR ".join('"%s"' % t.replace('"', '""') for t in qs)
    rows = conn.execute(
        """
        SELECT c.id AS chunk_id, c.document_id, c.seq, c.text,
               d.title AS doc_title, d.course AS course,
               bm25(chunks_fts) AS score
        FROM chunks_fts
        JOIN chunks c ON c.id = chunks_fts.rowid
        JOIN documents d ON d.id = c.document_id
        WHERE chunks_fts MATCH ?
        ORDER BY score
        LIMIT ?
        """,
        (match_expr, k),
    ).fetchall()
    results = []
    for i, r in enumerate(rows, start=1):
        results.append({
            "n": i,
            "chunk_id": r["chunk_id"],
            "document_id": r["document_id"],
            "doc_title": r["doc_title"],
            "course": r["course"] or "",
            "seq": r["seq"],
            "text": r["text"],
            "score": round(float(r["score"]), 4),
        })
    return results
