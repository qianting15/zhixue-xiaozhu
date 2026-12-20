# -*- coding: utf-8 -*-
"""自测题生成、判分与错题本。"""
import json
import random
import re
import sqlite3
from datetime import datetime, timedelta

from . import llm
from .documents import now

REVIEW_INTERVALS = (1, 3, 7)  # 反复答错 / 答对一次后的间隔复习天数

QUIZ_PROMPT = (
    "请根据下面的课程资料片段出 {count} 道自测题，用于期末复习。\n"
    "要求：\n"
    "1. 题型混合：约 60% 为单项选择题（type=choice），其余为简答题（type=short）；\n"
    "2. 选择题必须给出 4 个选项（options 数组，每个选项只写内容，不带“A.”等字母），answer 填写正确选项字母（A/B/C/D），"
    "explanation 写清为什么选它；\n"
    "3. 简答题的 answer 写参考答案要点，explanation 可给答题思路；\n"
    "4. 只输出一个 JSON 数组，不要输出任何解释或其他文字。数组每个元素的结构："
    '{{"type":"choice","stem":"题干","options":["选项1","选项2","选项3","选项4"],"answer":"A","explanation":"解析","knowledge_tag":"知识点"}}\n'
    "   或 {{\"type\":\"short\",\"stem\":\"题干\",\"answer\":\"参考答案\",\"explanation\":\"答题思路\",\"knowledge_tag\":\"知识点\"}}\n\n"
    "课程资料片段：\n{context}"
)

_FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.S)
_LETTERS = ["A", "B", "C", "D", "E", "F"]


def _pick_context(conn: sqlite3.Connection, document_id: int, limit_chars: int = 5000) -> tuple[str, str]:
    doc = conn.execute("SELECT title FROM documents WHERE id = ?", (document_id,)).fetchone()
    if not doc:
        raise ValueError("资料不存在")
    chunks = conn.execute("SELECT text FROM chunks WHERE document_id = ? ORDER BY seq", (document_id,)).fetchall()
    texts = [c["text"] for c in chunks]
    if not texts:
        raise ValueError("该资料没有可用片段")
    # 均匀抽取片段，控制总长度
    budget = limit_chars
    picked: list[str] = []
    step = max(1, len(texts) // 8)
    for i in range(0, len(texts), step):
        piece = texts[i]
        if budget <= 0:
            break
        picked.append(piece[:budget])
        budget -= len(piece)
    return doc["title"], "\n\n".join(picked)


def parse_questions_json(text: str) -> list[dict]:
    """从大模型输出中提取 JSON 数组并校验、规范化。"""
    text = (text or "").strip()
    m = _FENCE.search(text)
    if m:
        text = m.group(1).strip()
    data = None
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        start = min([i for i in (text.find("["), text.find("{")) if i >= 0] or [-1])
        if start >= 0:
            for opener, closer in (("[", "]"), ("{", "}")):
                s = text.find(opener)
                if s >= 0:
                    e = text.rfind(closer)
                    if e > s:
                        try:
                            data = json.loads(text[s:e + 1])
                            break
                        except json.JSONDecodeError:
                            continue
    if data is None:
        return []
    if isinstance(data, dict):
        data = data.get("questions") or data.get("items") or [data]
    if not isinstance(data, list):
        return []
    out: list[dict] = []
    for item in data:
        q = normalize_question(item)
        if q:
            out.append(q)
    return out


def normalize_question(item: dict) -> dict | None:
    if not isinstance(item, dict):
        return None
    stem = str(item.get("stem") or item.get("question") or "").strip()
    if not stem:
        return None
    qtype = str(item.get("type") or "").strip().lower()
    explanation = str(item.get("explanation") or "").strip()
    tag = str(item.get("knowledge_tag") or item.get("tag") or "").strip()
    if qtype in ("choice", "选择题", "单选", "single"):
        options = item.get("options") or []
        if not isinstance(options, list) or len(options) < 2:
            return None
        opts = [str(o).strip() for o in options[:4]]
        answer = str(item.get("answer") or "").strip().upper()[:1]
        if answer in "ABCD" and _LETTERS.index(answer) < len(opts):
            pass
        elif answer.isdigit() and 0 <= int(answer) - 1 < len(opts):
            answer = _LETTERS[int(answer) - 1]
        else:
            # 尝试按选项内容匹配
            raw = str(item.get("answer") or "").strip()
            hit = [i for i, o in enumerate(opts) if o == raw or o.lstrip("ABCD.、 ") == raw]
            if not hit:
                return None
            answer = _LETTERS[hit[0]]
        return {"type": "choice", "stem": stem, "options": opts, "answer": answer,
                "explanation": explanation, "knowledge_tag": tag}
    if qtype in ("short", "简答", "简答题", "essay"):
        answer = str(item.get("answer") or "").strip()
        if not answer:
            return None
        return {"type": "short", "stem": stem, "options": [], "answer": answer,
                "explanation": explanation, "knowledge_tag": tag}
    return None


_DEF_PATTERNS = [
    re.compile(r"([\u4e00-\u9fffA-Za-z0-9]{2,12})\s*(?:是指|指的是|是|称为|叫做|定义为)([^。；\n]{8,90})"),
]


def _extract_definitions(conn: sqlite3.Connection, document_id: int) -> list[dict]:
    rows = conn.execute("SELECT text FROM chunks WHERE document_id = ? ORDER BY seq", (document_id,)).fetchall()
    defs: list[dict] = []
    seen: set[str] = set()
    for r in rows:
        for sent in re.split(r"[。\n；]", r["text"]):
            sent = sent.strip()
            if len(sent) < 15:
                continue
            for m in _DEF_PATTERNS[0].finditer(sent):
                term, pred = m.group(1).strip(), m.group(2).strip()
                if term in seen or len(term) < 2:
                    continue
                seen.add(term)
                defs.append({"term": term, "pred": pred.rstrip("。"), "sentence": sent})
                break
    return defs


def _clip(text: str, limit: int = 48) -> str:
    return text if len(text) <= limit else text[:limit - 1] + "…"


def template_questions(conn: sqlite3.Connection, document_id: int, count: int) -> list[dict]:
    """无大模型时的模板出题：抽取“X 是指/是 …”定义句，混合生成 4 选 1 选择题与简答题。"""
    rows = conn.execute("SELECT text FROM chunks WHERE document_id = ? ORDER BY seq", (document_id,)).fetchall()
    defs = _extract_definitions(conn, document_id)
    questions: list[dict] = []
    used_terms: set[str] = set()
    # 1) 模板选择题：至少 4 条定义才能凑齐正确项 + 3 个干扰项
    if len(defs) >= 4:
        choice_n = max(1, count // 2) if count >= 2 else 0
        # 为填空题/简答题留出至少 2 条定义，避免全被选择题占用
        reserve = 2 if count >= 4 else 0
        choice_n = min(choice_n, max(1, len(defs) - reserve))
        for d in defs[:choice_n]:
            correct = d["pred"]
            others: list[str] = []
            seen_pred = {correct}
            for step in range(1, len(defs)):
                o = defs[(defs.index(d) + step) % len(defs)]
                if o["term"] == d["term"] or o["pred"] in seen_pred:
                    continue
                seen_pred.add(o["pred"])
                others.append(o["pred"])
                if len(others) >= 3:
                    break
            if len(others) < 3:
                continue
            raw_opts = [correct] + others
            rnd = random.Random(f"{document_id}-{d['term']}")
            order = list(range(len(raw_opts)))
            rnd.shuffle(order)
            opts = [_clip(raw_opts[k]) for k in order]
            if len(set(opts)) < 4:
                continue
            ans = _LETTERS[opts.index(_clip(correct))]
            questions.append({
                "type": "choice",
                "stem": f"下列关于「{d['term']}」的说法，哪一项是正确的？",
                "options": opts,
                "answer": ans,
                "explanation": f"资料原文：{d['sentence']}。",
                "knowledge_tag": d["term"],
            })
            used_terms.add(d["term"])
    # 1.5) 填空题（Cloze）：把定义句里的术语挖空，自动判分
    cloze_n = min(max(0, count // 4), max(0, len(defs) - len(used_terms) - 1))
    for d in defs:
        if cloze_n <= 0 or len(questions) >= count:
            break
        if d["term"] in used_terms or d["term"] not in d["sentence"]:
            continue
        used_terms.add(d["term"])
        cloze_n -= 1
        questions.append({
            "type": "cloze",
            "stem": f"填空：{d['sentence'].replace(d['term'], '____', 1)}",
            "options": [],
            "answer": d["term"],
            "explanation": f"资料原文：{d['sentence']}。",
            "knowledge_tag": d["term"],
        })
    # 2) 简答题：优先使用未出选择题的定义
    for d in defs:
        if len(questions) >= count:
            break
        if d["term"] in used_terms:
            continue
        used_terms.add(d["term"])
        questions.append({
                    "type": "short",
                    "stem": f"请解释「{d['term']}」的含义。",
                    "options": [],
                    "answer": f"{d['term']}是指{d['pred']}。",
                    "explanation": "答案摘自课程资料原文。",
                    "knowledge_tag": d["term"],
                })
    if len(questions) < count:
        # 兜底：抽取较长句子做“复述要点”题
        seen = set(used_terms)
        for r in rows:
            for sent in re.split(r"[。\n]", r["text"]):
                sent = sent.strip()
                if len(sent) < 20 or sent[:12] in seen:
                    continue
                seen.add(sent[:12])
                questions.append({
                    "type": "short",
                    "stem": f"请简述资料中关于「{sent[:14]}……」这一段的要点。",
                    "options": [],
                    "answer": sent[:120] + ("…" if len(sent) > 120 else ""),
                    "explanation": "答案摘自课程资料原文。",
                    "knowledge_tag": "",
                })
                if len(questions) >= count:
                    break
            if len(questions) >= count:
                break
    return questions[:count]


def generate_wrong_quiz(conn: sqlite3.Connection, count: int = 5, knowledge_tag: str | None = None) -> dict:
    """从错题本中抽取未解决的错题重新组卷，可按知识点筛选。"""
    count = max(1, min(int(count), 10))
    sql = (
        "SELECT q.*, qz.document_id AS src_doc FROM wrong_questions w JOIN questions q ON q.id = w.question_id "
        "JOIN quizzes qz ON qz.id = q.quiz_id WHERE w.resolved = 0"
    )
    params: list = []
    tag = (knowledge_tag or "").strip()
    if tag:
        sql += " AND COALESCE(NULLIF(TRIM(q.knowledge_tag), ''), '未标注') = ?"
        params.append(tag)
    sql += " ORDER BY w.last_wrong_at ASC, q.id ASC LIMIT ?"
    params.append(count)
    rows = conn.execute(sql, params).fetchall()
    if not rows:
        if tag:
            raise ValueError(f"知识点「{tag}」下没有待复习的错题")
        raise ValueError("错题本里还没有待复习的题目")
    title = f"错题重练 · {tag}" if tag else f"错题重练（{len(rows)} 题）"
    cur = conn.execute("INSERT INTO quizzes(document_id, title, source, created_at) VALUES (?,?,?,?)",
                       (rows[0]["src_doc"], title, "wrong", now()))
    quiz_id = cur.lastrowid
    for r in rows:
        conn.execute(
            "INSERT INTO questions(quiz_id, type, stem, options_json, answer, explanation, knowledge_tag, origin_id) VALUES (?,?,?,?,?,?,?,?)",
            (quiz_id, r["type"], r["stem"], r["options_json"], r["answer"], r["explanation"], r["knowledge_tag"], r["id"]),
        )
    conn.commit()
    return get_quiz(conn, quiz_id, with_answer=True)


def generate_quiz(conn: sqlite3.Connection, document_id: int, count: int = 5) -> dict:
    count = max(1, min(int(count), 10))
    title, context = _pick_context(conn, document_id)
    cfg = llm.get_settings(conn)
    questions: list[dict] = []
    source = "template"
    if llm.is_configured(cfg):
        prompt = QUIZ_PROMPT.format(count=count, context=context)
        for attempt in range(2):
            try:
                raw = llm.chat(cfg, [{"role": "user", "content": prompt}], temperature=0.3, max_tokens=2500)
                questions = parse_questions_json(raw)
            except llm.LLMError:
                questions = []
            if len(questions) >= count:
                questions = questions[:count]
                source = "llm"
                break
            if len(questions) >= max(1, count // 2) and attempt == 1:
                source = "llm"
                break
    if not questions:
        questions = template_questions(conn, document_id, count)
        source = "template"
    if not questions:
        raise ValueError("未能生成题目：该资料内容过少")
    cur = conn.execute("INSERT INTO quizzes(document_id, title, source, created_at) VALUES (?,?,?,?)",
                       (document_id, f"{title} · 自测题", source, now()))
    quiz_id = cur.lastrowid
    for q in questions:
        conn.execute(
            "INSERT INTO questions(quiz_id, type, stem, options_json, answer, explanation, knowledge_tag) VALUES (?,?,?,?,?,?,?)",
            (quiz_id, q["type"], q["stem"], json.dumps(q["options"], ensure_ascii=False), q["answer"],
             q["explanation"], q["knowledge_tag"]),
        )
    conn.commit()
    return get_quiz(conn, quiz_id, with_answer=True)


def _q_row(r: sqlite3.Row, with_answer: bool) -> dict:
    d = {
        "id": r["id"], "quiz_id": r["quiz_id"], "type": r["type"], "stem": r["stem"],
        "options": json.loads(r["options_json"] or "[]"), "knowledge_tag": r["knowledge_tag"],
    }
    if with_answer:
        d["answer"] = r["answer"]
        d["explanation"] = r["explanation"]
    return d


def get_quiz(conn: sqlite3.Connection, quiz_id: int, with_answer: bool = False) -> dict | None:
    r = conn.execute(
        "SELECT q.*, d.title AS doc_title FROM quizzes q LEFT JOIN documents d ON d.id = q.document_id WHERE q.id = ?",
        (quiz_id,)).fetchone()
    if not r:
        return None
    qs = conn.execute("SELECT * FROM questions WHERE quiz_id = ? ORDER BY id", (quiz_id,)).fetchall()
    return {
        "id": r["id"], "document_id": r["document_id"], "title": r["title"], "source": r["source"],
        "doc_title": r["doc_title"] or "", "created_at": r["created_at"],
        "questions": [_q_row(q, with_answer) for q in qs],
    }


def list_quizzes(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute(
        "SELECT q.id, q.title, q.source, q.created_at, q.document_id, d.title AS doc_title, "
        "(SELECT COUNT(*) FROM questions x WHERE x.quiz_id = q.id) AS question_count "
        "FROM quizzes q LEFT JOIN documents d ON d.id = q.document_id ORDER BY q.id DESC LIMIT 50").fetchall()
    return [dict(r) for r in rows]


def _norm(s: str) -> str:
    return re.sub(r"[\s，。；：、,.;:!?！？\"'“”‘’()（）]", "", (s or "").strip().lower())


def grade_attempt(conn: sqlite3.Connection, question_id: int, user_answer: str = "",
                  self_correct: bool | None = None) -> dict:
    r = conn.execute("SELECT * FROM questions WHERE id = ?", (question_id,)).fetchone()
    if not r:
        raise ValueError("题目不存在")
    # 错题重练卷里的题目是原错题的副本，判分时要回写到原题目的错题记录上
    target_id = r["origin_id"] if "origin_id" in r.keys() and r["origin_id"] else question_id
    answer = r["answer"]
    if r["type"] == "choice":
        is_correct = str(user_answer or "").strip().upper()[:1] == answer.strip().upper()[:1]
    elif r["type"] == "cloze":
        if self_correct is not None:
            is_correct = bool(self_correct)
        else:
            is_correct = bool(_norm(user_answer)) and _norm(user_answer) == _norm(answer)
    else:
        if self_correct is not None:
            is_correct = bool(self_correct)
        else:
            is_correct = bool(_norm(user_answer)) and (_norm(user_answer) == _norm(answer) or _norm(user_answer) in _norm(answer))
    conn.execute("INSERT INTO attempts(question_id, user_answer, is_correct, created_at) VALUES (?,?,?,?)",
                 (question_id, user_answer or "", 1 if is_correct else 0, now()))
    resolved_from_wrong = False
    in_wrong_book = False
    streak_ok = 0
    remaining = 0
    if is_correct:
        w = conn.execute("SELECT * FROM wrong_questions WHERE question_id = ? AND resolved = 0", (target_id,)).fetchone()
        if w:
            in_wrong_book = True
            streak_ok = (w["streak_ok"] or 0) + 1
            if streak_ok >= 2:
                # 连续答对 2 次：移出错题本
                conn.execute("UPDATE wrong_questions SET streak_ok = ?, resolved = 1, next_review_at = '' WHERE question_id = ?",
                             (streak_ok, target_id))
                resolved_from_wrong = True
                remaining = 0
            else:
                # 答对 1 次：保留在错题本，按 1 天间隔安排下一次复习
                next_at = (datetime.now() + timedelta(days=REVIEW_INTERVALS[0])).isoformat(timespec="seconds")
                conn.execute(
                    "UPDATE wrong_questions SET streak_ok = ?, review_stage = MAX(review_stage, 1), next_review_at = ? WHERE question_id = ?",
                    (streak_ok, next_at, target_id))
                remaining = 1
    else:
        # 答错：新错题立即待复习；反复答错的错题按 1/3/7 天拉长复习间隔
        w = conn.execute("SELECT * FROM wrong_questions WHERE question_id = ?", (target_id,)).fetchone()
        if w and not w["resolved"]:
            stage = min((w["review_stage"] or 0) + 1, len(REVIEW_INTERVALS))
            next_at = (datetime.now() + timedelta(days=REVIEW_INTERVALS[stage - 1])).isoformat(timespec="seconds")
        else:
            stage, next_at = 0, ""
        conn.execute(
            "INSERT INTO wrong_questions(question_id, wrong_count, resolved, streak_ok, review_stage, next_review_at, last_wrong_at) "
            "VALUES (?, 1, 0, 0, ?, ?, ?) "
            "ON CONFLICT(question_id) DO UPDATE SET wrong_count = wrong_count + 1, resolved = 0, streak_ok = 0, "
            "review_stage = excluded.review_stage, next_review_at = excluded.next_review_at, last_wrong_at = excluded.last_wrong_at",
            (target_id, stage, next_at, now()))
        in_wrong_book = True
        remaining = 2
    conn.commit()
    return {"question_id": question_id, "is_correct": is_correct, "answer": answer,
            "explanation": r["explanation"], "resolved_from_wrong": resolved_from_wrong,
            "in_wrong_book": in_wrong_book, "streak_ok": streak_ok, "wrong_streak_remaining": remaining}


def list_wrong_questions(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute(
        "SELECT w.question_id, w.wrong_count, w.last_wrong_at, w.streak_ok, w.next_review_at, "
        "q.*, qz.title AS quiz_title, d.title AS doc_title "
        "FROM wrong_questions w JOIN questions q ON q.id = w.question_id "
        "LEFT JOIN quizzes qz ON qz.id = q.quiz_id LEFT JOIN documents d ON d.id = qz.document_id "
        "WHERE w.resolved = 0 ORDER BY w.last_wrong_at DESC").fetchall()
    current = now()
    out = []
    for r in rows:
        d = _q_row(r, with_answer=True)
        d["wrong_count"] = r["wrong_count"]
        d["last_wrong_at"] = r["last_wrong_at"]
        d["streak_ok"] = r["streak_ok"] or 0
        d["next_review_at"] = r["next_review_at"] or ""
        d["due"] = (not d["next_review_at"]) or d["next_review_at"] <= current
        d["doc_title"] = r["doc_title"] or ""
        out.append(d)
    return out


def stats(conn: sqlite3.Connection) -> dict:
    from datetime import date, timedelta

    one = lambda sql: conn.execute(sql).fetchone()[0]  # noqa: E731
    total = one("SELECT COUNT(*) FROM attempts")
    correct = one("SELECT COUNT(*) FROM attempts WHERE is_correct = 1")

    # 近 7 天答题趋势（含无答题记录的日期，total=0）
    today = date.today()
    by_day = {
        r["d"]: r
        for r in conn.execute(
            "SELECT substr(created_at, 1, 10) AS d, COUNT(*) AS total, SUM(is_correct) AS correct "
            "FROM attempts GROUP BY d"
        ).fetchall()
    }
    trend = []
    for i in range(6, -1, -1):
        d = (today - timedelta(days=i)).isoformat()
        r = by_day.get(d)
        trend.append({"date": d, "total": r["total"] if r else 0, "correct": (r["correct"] or 0) if r else 0})

    # 未解决错题按知识点分布
    tag_rows = conn.execute(
        "SELECT COALESCE(NULLIF(TRIM(q.knowledge_tag), ''), '未标注') AS tag, COUNT(*) AS c "
        "FROM wrong_questions w JOIN questions q ON q.id = w.question_id "
        "WHERE w.resolved = 0 GROUP BY tag ORDER BY c DESC, tag"
    ).fetchall()
    now_str = now()
    due_wrong = conn.execute(
        "SELECT COUNT(*) FROM wrong_questions WHERE resolved = 0 AND (next_review_at = '' OR next_review_at <= ?)",
        (now_str,),
    ).fetchone()[0]
    doc_rows = conn.execute(
        "SELECT d.id AS document_id, d.title, COUNT(a.id) AS total, COALESCE(SUM(a.is_correct), 0) AS correct "
        "FROM documents d LEFT JOIN quizzes qz ON qz.document_id = d.id "
        "LEFT JOIN questions q ON q.quiz_id = qz.id LEFT JOIN attempts a ON a.question_id = q.id "
        "GROUP BY d.id ORDER BY total DESC, d.id"
    ).fetchall()
    by_doc = []
    for r in doc_rows:
        t = r["total"] or 0
        c = r["correct"] or 0
        by_doc.append({"document_id": r["document_id"], "title": r["title"], "total": t,
                       "correct": c, "accuracy": round(c / t * 100, 1) if t else 0.0})

    heatmap = []
    for i in range(83, -1, -1):
        d = (today - timedelta(days=i)).isoformat()
        r = by_day.get(d)
        heatmap.append({"date": d, "total": r["total"] if r else 0, "correct": (r["correct"] or 0) if r else 0})
    streak_days = 0
    for i in range(0, 400):
        d = (today - timedelta(days=i)).isoformat()
        r = by_day.get(d)
        if r and r["total"]:
            streak_days += 1
        else:
            break
    tag_rows2 = conn.execute(
        "SELECT COALESCE(NULLIF(TRIM(q.knowledge_tag), ''), '未标注') AS tag, COUNT(a.id) AS total, "
        "COALESCE(SUM(a.is_correct), 0) AS correct FROM attempts a JOIN questions q ON q.id = a.question_id "
        "GROUP BY tag ORDER BY total DESC, tag"
    ).fetchall()
    tag_accuracy = []
    for r in tag_rows2:
        t = r["total"] or 0
        c = r["correct"] or 0
        tag_accuracy.append({"tag": r["tag"], "total": t, "correct": c,
                             "accuracy": round(c / t * 100, 1) if t else 0.0})
    goal_row = conn.execute("SELECT value FROM settings WHERE key = 'daily_goal'").fetchone()
    try:
        daily_goal = max(1, min(200, int(goal_row["value"]))) if goal_row else 20
    except (TypeError, ValueError):
        daily_goal = 20
    today_row = by_day.get(today.isoformat())

    return {
        "documents": one("SELECT COUNT(*) FROM documents"),
        "chunks": one("SELECT COUNT(*) FROM chunks"),
        "sessions": one("SELECT COUNT(*) FROM qa_sessions"),
        "questions": one("SELECT COUNT(*) FROM questions"),
        "quizzes": one("SELECT COUNT(*) FROM quizzes"),
        "attempts": total,
        "correct": correct,
        "accuracy": round(correct / total * 100, 1) if total else 0.0,
        "wrong_open": one("SELECT COUNT(*) FROM wrong_questions WHERE resolved = 0"),
        "due_wrong": due_wrong,
        "trend": trend,
        "wrong_tags": [{"tag": r["tag"], "count": r["c"]} for r in tag_rows],
        "by_doc": by_doc,
        "heatmap": heatmap,
        "tag_accuracy": tag_accuracy,
        "daily_goal": daily_goal,
        "today_attempts": today_row["total"] if today_row else 0,
        "streak_days": streak_days,
    }


def set_daily_goal(conn: sqlite3.Connection, goal: int) -> int:
    goal = max(1, min(200, int(goal)))
    conn.execute("INSERT INTO settings(key,value) VALUES('daily_goal',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                 (str(goal),))
    conn.commit()
    return goal


def flashcards(conn: sqlite3.Connection, document_id: int | None = None, limit: int = 200) -> list[dict]:
    """从资料的定义句中提取闪卡（正面：术语，背面：定义 + 原句）。"""
    if document_id:
        docs = conn.execute("SELECT id, title FROM documents WHERE id = ?", (document_id,)).fetchall()
    else:
        docs = conn.execute("SELECT id, title FROM documents ORDER BY id").fetchall()
    cards = []
    for d in docs:
        for item in _extract_definitions(conn, d["id"]):
            cards.append({"term": item["term"], "definition": item["pred"], "sentence": item["sentence"],
                          "document_id": d["id"], "doc_title": d["title"]})
            if len(cards) >= limit:
                return cards
    return cards


def flashcards_csv(conn: sqlite3.Connection, document_id: int | None = None) -> str:
    """导出 Anki 可直接导入的 CSV 闪卡（Front, Back, Tags）。"""
    import csv
    import io
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Front", "Back", "Tags"])
    for card in flashcards(conn, document_id):
        w.writerow([card["term"], card["definition"], card["doc_title"]])
    return "\ufeff" + buf.getvalue()
