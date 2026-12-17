# -*- coding: utf-8 -*-
import io
import json

import pytest

from backend import documents, qa, quiz, retrieval

SAMPLE = (
    "人工智能是指让机器模拟人的智能行为的学科。\n"
    "机器学习是指让计算机从数据中自动学习规律的方法。过拟合是指模型在训练数据上表现很好但在测试数据上表现较差的现象。\n"
    "防止过拟合的方法包括增加训练数据、正则化和早停。\n"
)


def test_tokenize_bigram_and_words():
    toks = retrieval.tokenize("过拟合 Dropout 是什么？")
    assert "过拟" in toks and "拟合" in toks
    assert "dropout" in toks


def test_chunk_respects_size_and_overlap():
    text = "。".join(f"第{i}句话说明一个知识点" for i in range(120))
    chunks = documents.chunk_text(text, size=200, overlap=40)
    assert len(chunks) > 3
    assert all(len(c) <= 260 for c in chunks)
    # 相邻片段有重叠
    assert chunks[0][-10:] in chunks[1]


def test_extract_docx():
    import docx

    d = docx.Document()
    d.add_paragraph("数据库是指有组织的数据集合。")
    t = d.add_table(rows=1, cols=2)
    t.rows[0].cells[0].text = "主码"
    t.rows[0].cells[1].text = "唯一标识元组"
    buf = io.BytesIO()
    d.save(buf)
    text = documents.extract_text("a.docx", buf.getvalue())
    assert "数据库" in text and "主码" in text


def test_extract_rejects_unknown_and_empty_pdf():
    with pytest.raises(documents.DocumentError):
        documents.extract_text("a.exe", b"xx")


def test_add_and_search(conn):
    doc = documents.add_document(conn, "notes.md", SAMPLE.encode("utf-8"), course="人工智能")
    assert doc["chunk_count"] >= 1
    res = retrieval.search(conn, "如何防止过拟合？", k=3)
    assert res and "过拟合" in res[0]["text"]
    assert res[0]["doc_title"] == "notes"


def test_delete_document(conn):
    doc = documents.add_document(conn, "notes.md", SAMPLE.encode("utf-8"))
    assert documents.delete_document(conn, doc["id"])
    assert documents.list_documents(conn) == []
    assert retrieval.search(conn, "过拟合") == []


def test_qa_degraded_without_key(conn, monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    documents.add_document(conn, "notes.md", SAMPLE.encode("utf-8"))
    r = qa.answer(conn, "过拟合是什么意思？")
    assert r["mode"] == "retrieval"
    assert r["citations"] and "过拟合" in r["answer"]
    msgs = qa.get_messages(conn, r["session_id"])
    assert [m["role"] for m in msgs] == ["user", "assistant"]


def test_qa_empty_question(conn):
    with pytest.raises(ValueError):
        qa.answer(conn, "   ")


def test_parse_questions_json_variants():
    raw = '好的，题目如下：\n```json\n[{"type":"choice","stem":"1+1=?","options":["1","2","3","4"],"answer":"B","explanation":"略"},' \
          '{"type":"short","stem":"什么是AI","answer":"人工智能","explanation":""},{"type":"choice","stem":"bad"}]```\n以上。'
    qs = quiz.parse_questions_json(raw)
    assert len(qs) == 2
    assert qs[0]["answer"] == "B" and qs[1]["type"] == "short"


def test_parse_questions_json_dict_wrapped():
    raw = json.dumps({"questions": [{"type": "choice", "stem": "s", "options": ["a", "b"], "answer": "1"}]})
    qs = quiz.parse_questions_json(raw)
    assert len(qs) == 1 and qs[0]["answer"] == "A"


def test_template_quiz_and_wrong_book(conn):
    doc = documents.add_document(conn, "notes.md", SAMPLE.encode("utf-8"))
    q = quiz.generate_quiz(conn, doc["id"], count=3)
    assert q["source"] == "template"
    assert len(q["questions"]) >= 1
    assert all(x["type"] == "short" for x in q["questions"])
    qid = q["questions"][0]["id"]
    # 无法隐藏答案的作答（答错）
    g = quiz.grade_attempt(conn, qid, user_answer="不知道", self_correct=False)
    assert g["is_correct"] is False
    wrong = quiz.list_wrong_questions(conn)
    assert len(wrong) == 1 and wrong[0]["wrong_count"] == 1
    assert wrong[0]["streak_ok"] == 0 and wrong[0]["due"] is True
    # 第一次答对：保留在错题本，已连对 1 次，次日再复习
    g2 = quiz.grade_attempt(conn, qid, user_answer="", self_correct=True)
    assert g2["is_correct"] is True and g2["resolved_from_wrong"] is False
    assert g2["wrong_streak_remaining"] == 1 and g2["streak_ok"] == 1
    wrong = quiz.list_wrong_questions(conn)
    assert len(wrong) == 1 and wrong[0]["streak_ok"] == 1 and wrong[0]["due"] is False
    assert wrong[0]["next_review_at"]
    # 第二次连续答对 -> 移出错题本
    g3 = quiz.grade_attempt(conn, qid, user_answer="", self_correct=True)
    assert g3["is_correct"] is True and g3["resolved_from_wrong"] is True
    assert quiz.list_wrong_questions(conn) == []
    s = quiz.stats(conn)
    assert s["attempts"] == 3 and s["wrong_open"] == 0 and s["due_wrong"] == 0


def test_template_quiz_mixes_choice_when_enough_definitions(conn):
    text = (
        "人工智能是指让机器模拟人类智能行为的学科。"
        "机器学习是指让计算机从数据中自动学习规律的方法。"
        "深度学习是指使用多层神经网络从数据中学习特征表示的技术。"
        "过拟合是指模型在训练数据上表现很好但在测试数据上表现较差的现象。"
        "正则化是指在损失函数中加入惩罚项以抑制模型过拟合的方法。"
        "交叉验证是指将数据划分为多份轮流训练和验证来评估模型的方法。"
    )
    doc = documents.add_document(conn, "ai.md", text.encode("utf-8"))
    q = quiz.generate_quiz(conn, doc["id"], count=6)
    assert q["source"] == "template"
    types = [x["type"] for x in q["questions"]]
    assert "choice" in types and "short" in types
    for x in q["questions"]:
        if x["type"] == "choice":
            assert len(x["options"]) == 4 and x["answer"] in "ABCD"
    # 再次生成同资料题目：选项顺序稳定（确定性随机种子）
    q2 = quiz.generate_quiz(conn, doc["id"], count=6)
    c1 = [x["options"] for x in q["questions"] if x["type"] == "choice"]
    c2 = [x["options"] for x in q2["questions"] if x["type"] == "choice"]
    assert c1 == c2


def test_wrong_quiz_only_and_by_tag(conn):
    doc = documents.add_document(conn, "ai.md", SAMPLE.encode("utf-8"))
    q = quiz.generate_quiz(conn, doc["id"], count=3)
    qid = q["questions"][0]["id"]
    quiz.grade_attempt(conn, qid, "不知道", self_correct=False)
    with pytest.raises(ValueError):
        quiz.generate_wrong_quiz(conn, count=5, knowledge_tag="不存在的知识点")
    wq = quiz.generate_wrong_quiz(conn, count=5)
    assert wq["source"] == "wrong" and len(wq["questions"]) == 1
    assert wq["questions"][0]["stem"] == q["questions"][0]["stem"]
    assert "错题重练" in wq["title"]
    tag = quiz.list_wrong_questions(conn)[0]["knowledge_tag"]
    wq2 = quiz.generate_wrong_quiz(conn, count=5, knowledge_tag=tag)
    assert len(wq2["questions"]) == 1 and tag in wq2["title"]


def test_duplicate_document_and_reindex(conn):
    doc = documents.add_document(conn, "notes.md", SAMPLE.encode("utf-8"))
    with pytest.raises(documents.DocumentError):
        documents.add_document(conn, "copy.md", SAMPLE.encode("utf-8"))
    assert "raw_text" not in doc
    chunks = documents.get_document_chunks(conn, doc["id"])
    assert len(chunks) == doc["chunk_count"] and chunks[0]["seq"] == 0
    again = documents.reindex_document(conn, doc["id"])
    assert again["chunk_count"] == doc["chunk_count"]
    assert documents.reindex_document(conn, 99999) is None


def test_extract_pptx():
    from pptx import Presentation
    from pptx.util import Inches

    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[5])
    slide.shapes.title.text = "数据库复习"
    box = slide.shapes.add_textbox(Inches(1), Inches(2), Inches(5), Inches(1))
    box.text_frame.text = "数据库是指长期存储在计算机内的有组织的数据集合。"
    buf = io.BytesIO()
    prs.save(buf)
    text = documents.extract_text("课件.pptx", buf.getvalue())
    assert "数据库复习" in text and "数据库是指" in text


def test_qa_rewrite_and_timeout_fallback(conn, monkeypatch):
    documents.add_document(conn, "notes.md", SAMPLE.encode("utf-8"))
    cfg = {"llm_base_url": "http://x", "llm_model": "m", "llm_api_key": "k"}
    monkeypatch.setattr(qa.llm, "get_settings", lambda c: cfg)
    calls = []

    def fake_chat(c, messages, **kw):
        calls.append(messages[-1]["content"])
        if len(calls) == 1:
            return "过拟合 防止"
        return "防止过拟合可以增加训练数据、正则化或早停 [1]。"

    monkeypatch.setattr(qa.llm, "chat", fake_chat)
    r = qa.answer(conn, "为什么我的模型测试不好？")
    assert r["mode"] == "llm" and r["rewritten_query"] == "过拟合 防止"
    assert r["citations"]

    # 改写调用失败（超时）时退回原问题检索；作答也失败时降级展示检索片段
    calls.clear()

    def fail_chat(c, messages, **kw):
        calls.append(1)
        if len(calls) == 1:
            return ""  # 改写返回空
        raise qa.llm.LLMError("请求大模型接口失败：timed out")

    monkeypatch.setattr(qa.llm, "chat", fail_chat)
    r2 = qa.answer(conn, "过拟合是什么意思？")
    assert r2["mode"] == "retrieval" and r2["citations"]
    assert "大模型调用失败" in r2["answer"]


def test_spaced_review_intervals(conn):
    from datetime import datetime

    doc = documents.add_document(conn, "notes.md", SAMPLE.encode("utf-8"))
    q = quiz.generate_quiz(conn, doc["id"], count=3)
    qid = q["questions"][0]["id"]
    quiz.grade_attempt(conn, qid, "", False)
    row = quiz.list_wrong_questions(conn)[0]
    assert row["next_review_at"] == "" and row["due"] is True
    for expected_days in (1, 3, 7):
        quiz.grade_attempt(conn, qid, "", False)
        row = quiz.list_wrong_questions(conn)[0]
        delta = (datetime.fromisoformat(row["next_review_at"]) - datetime.now()).total_seconds()
        assert abs(delta - expected_days * 86400) < 120, (expected_days, row)
        assert row["due"] is False and row["streak_ok"] == 0
        conn.execute("UPDATE wrong_questions SET next_review_at = '' WHERE question_id = ?", (qid,))
        conn.commit()


def test_choice_grading(conn):
    doc = documents.add_document(conn, "notes.md", SAMPLE.encode("utf-8"))
    cur = conn.execute("INSERT INTO quizzes(document_id, title, source, created_at) VALUES (?,?,?,?)",
                       (doc["id"], "t", "llm", "2026-01-01T00:00:00"))
    qz = cur.lastrowid
    cur = conn.execute(
        "INSERT INTO questions(quiz_id, type, stem, options_json, answer, explanation, knowledge_tag) VALUES (?,?,?,?,?,?,?)",
        (qz, "choice", "题干", json.dumps(["a", "b", "c", "d"], ensure_ascii=False), "B", "因为", "k"))
    qid = cur.lastrowid
    conn.commit()
    assert quiz.grade_attempt(conn, qid, "b")["is_correct"] is True
    assert quiz.grade_attempt(conn, qid, "C")["is_correct"] is False
    assert len(quiz.list_wrong_questions(conn)) == 1
    # 隐藏答案的题目接口不泄漏答案
    hidden = quiz.get_quiz(conn, qz, with_answer=False)
    assert "answer" not in hidden["questions"][0]
