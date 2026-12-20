# -*- coding: utf-8 -*-
"""中文混合检索：CJK 二元切分 + FTS5 BM25 + 轻量本地向量余弦相似度。"""
import hashlib
import math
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


_VEC_DIM = 192


def _embed_tokens(tokens: list[str]) -> list[float]:
    """把检索词哈希到固定维度并做 L2 归一化（无需额外模型/依赖的轻量向量）。"""
    vec = [0.0] * _VEC_DIM
    for tok in tokens:
        digest = hashlib.blake2b(tok.encode("utf-8"), digest_size=4).digest()
        h = int.from_bytes(digest, "big")
        sign = 1.0 if (h & 1) else -1.0
        vec[(h >> 1) % _VEC_DIM] += sign
    norm = math.sqrt(sum(v * v for v in vec))
    if norm:
        vec = [v / norm for v in vec]
    return vec


def _cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def search(conn: sqlite3.Connection, question: str, k: int = 5) -> list[dict]:
    """BM25 与本地哈希向量加权的混合检索，返回最相关的 k 个片段（score 越大越相关）。"""
    qs = query_tokens(question)
    if not qs:
        return []
    match_expr = " OR ".join('"%s"' % t.replace('"', '""') for t in qs)
    fts_rows = conn.execute(
        """
        SELECT c.id AS chunk_id, c.document_id, c.seq, c.text,
               d.title AS doc_title, d.course AS course,
               bm25(chunks_fts) AS score
        FROM chunks_fts
        JOIN chunks c ON c.id = chunks_fts.rowid
        JOIN documents d ON d.id = c.document_id
        WHERE chunks_fts MATCH ?
        ORDER BY score
        LIMIT 50
        """,
        (match_expr,),
    ).fetchall()
    fts_info: dict[int, dict] = {}
    for r in fts_rows:
        raw = abs(float(r["score"] or 0.0))
        fts_info[r["chunk_id"]] = {
            "row": r,
            "bm25": raw / (raw + 1.0),
        }

    qvec = _embed_tokens(qs)
    vec_scores: dict[int, float] = {}
    rows_all = conn.execute(
        "SELECT c.id AS chunk_id, c.document_id, c.seq, c.text, d.title AS doc_title, d.course AS course "
        "FROM chunks c JOIN documents d ON d.id = c.document_id"
    ).fetchall()
    for r in rows_all:
        cos = _cosine(qvec, _embed_tokens(tokenize(r["text"])))
        if cos > 0.08:
            vec_scores[r["chunk_id"]] = cos

    candidates = set(fts_info) | set(vec_scores)
    scored = []
    for cid in candidates:
        row = fts_info[cid]["row"] if cid in fts_info else next(r for r in rows_all if r["chunk_id"] == cid)
        bm25_norm = fts_info[cid]["bm25"] if cid in fts_info else 0.0
        cos = vec_scores.get(cid, 0.0)
        combined = 0.62 * bm25_norm + 0.38 * cos
        scored.append((combined, cid, row, bm25_norm, cos))
    scored.sort(key=lambda item: (-item[0], item[1]))
    results = []
    for i, (combined, _cid, r, bm25_norm, cos) in enumerate(scored[:k], start=1):
        results.append({
            "n": i,
            "chunk_id": r["chunk_id"],
            "document_id": r["document_id"],
            "doc_title": r["doc_title"],
            "course": r["course"] or "",
            "seq": r["seq"],
            "text": r["text"],
            "score": round(combined, 4),
            "bm25": round(bm25_norm, 4),
            "vector": round(cos, 4),
            "method": "hybrid",
        })
    return results
