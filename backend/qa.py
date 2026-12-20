# -*- coding: utf-8 -*-
"""资料问答：检索 + 大模型作答（带引用），无 Key 时降级为展示检索片段。"""
import json
import sqlite3

from . import llm, retrieval
from .documents import now

SYSTEM_PROMPT = (
    "你是课程复习助手“鲸音学园”。请只依据下面编号的资料片段回答用户问题：\n"
    "1. 回答中用到哪条资料，就在句末用 [编号] 标注，例如 [1]；\n"
    "2. 资料不足以回答时，直接回答“资料中没有相关内容”，不要编造；\n"
    "3. 回答简洁、条理清晰，使用中文。\n\n"
    "资料片段：\n{context}"
)

REWRITE_PROMPT = (
    "请把下面的学习问题改写成 3 到 6 个用于资料检索的关键词或同义说法，"
    "只输出一行关键词，用空格分隔，不要解释，不要编号。\n问题：{question}"
)


def rewrite_query(cfg: dict, question: str) -> str:
    """大模型可用时把口语化问题改写为检索关键词；失败或为空时返回空串（退回原问题检索）。"""
    try:
        raw = llm.chat(cfg, [{"role": "user", "content": REWRITE_PROMPT.format(question=question)}],
                       temperature=0, max_tokens=60)
    except llm.LLMError:
        return ""
    return " ".join((raw or "").split())[:120]


def build_context(citations: list[dict]) -> str:
    return "\n".join(f"[{c['n']}] 《{c['doc_title']}》\n{c['text']}" for c in citations)


def degraded_answer(citations: list[dict]) -> str:
    if not citations:
        return "资料库中没有找到与这个问题相关的内容。请先上传相关课程资料，或换一种问法。"
    head = "当前未配置大模型 API Key（或大模型调用失败），下面先列出检索到的资料片段，配置后可由大模型自动总结作答：\n"
    lines = [f"[{c['n']}] 《{c['doc_title']}》\n{c['text'][:300]}{'…' if len(c['text']) > 300 else ''}"
             for c in citations[:3]]
    return head + "\n\n".join(lines)


def ensure_session(conn: sqlite3.Connection, session_id: int | None, question: str) -> int:
    if session_id:
        row = conn.execute("SELECT id FROM qa_sessions WHERE id = ?", (session_id,)).fetchone()
        if row:
            return session_id
    cur = conn.execute("INSERT INTO qa_sessions(title, created_at) VALUES (?, ?)",
                       (question.strip()[:30] or "新会话", now()))
    conn.commit()
    return cur.lastrowid


def answer(conn: sqlite3.Connection, question: str, session_id: int | None = None) -> dict:
    question = (question or "").strip()
    if not question:
        raise ValueError("问题不能为空")
    mode = "retrieval"
    text: str
    cfg = llm.get_settings(conn)
    rewritten = ""
    if llm.is_configured(cfg):
        rewritten = rewrite_query(cfg, question)
    citations = retrieval.search(conn, f"{question} {rewritten}".strip() if rewritten else question, k=5)
    if not citations and rewritten:
        citations = retrieval.search(conn, question, k=5)
    if citations and llm.is_configured(cfg):
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT.format(context=build_context(citations))},
            {"role": "user", "content": question},
        ]
        try:
            text = llm.chat(cfg, messages, temperature=0.2, max_tokens=1200)
            mode = "llm"
            if not text:
                text = degraded_answer(citations)
                mode = "retrieval"
        except llm.LLMError as e:
            text = f"（大模型调用失败：{e}）\n\n" + degraded_answer(citations)
            mode = "retrieval"
    elif citations:
        text = degraded_answer(citations)
    else:
        text = "资料库中没有找到与这个问题相关的内容。请先上传相关课程资料，或换一种问法。"

    sid = ensure_session(conn, session_id, question)
    conn.execute("INSERT INTO qa_messages(session_id, role, content, citations_json, mode, created_at) VALUES (?,?,?,?,?,?)",
                 (sid, "user", question, "[]", "", now()))
    conn.execute("INSERT INTO qa_messages(session_id, role, content, citations_json, mode, created_at) VALUES (?,?,?,?,?,?)",
                 (sid, "assistant", text, json.dumps(citations, ensure_ascii=False), mode, now()))
    conn.commit()
    return {"session_id": sid, "question": question, "answer": text, "citations": citations, "mode": mode,
            "rewritten_query": rewritten}


def list_sessions(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute(
        "SELECT s.id, s.title, s.created_at, (SELECT COUNT(*) FROM qa_messages m WHERE m.session_id = s.id) AS msg_count "
        "FROM qa_sessions s ORDER BY s.id DESC LIMIT 50"
    ).fetchall()
    return [dict(r) for r in rows]


def get_messages(conn: sqlite3.Connection, session_id: int) -> list[dict]:
    rows = conn.execute("SELECT * FROM qa_messages WHERE session_id = ? ORDER BY id", (session_id,)).fetchall()
    out = []
    for r in rows:
        out.append({
            "id": r["id"], "session_id": r["session_id"], "role": r["role"], "content": r["content"],
            "citations": json.loads(r["citations_json"] or "[]"), "mode": r["mode"], "created_at": r["created_at"],
        })
    return out


def delete_session(conn: sqlite3.Connection, session_id: int) -> bool:
    cur = conn.execute("DELETE FROM qa_sessions WHERE id = ?", (session_id,))
    conn.commit()
    return cur.rowcount > 0
