# -*- coding: utf-8 -*-
import io

from backend import documents, export


def _add(conn, text: str, title: str = "人工智能笔记") -> dict:
    return documents.add_document(conn, "notes.md", text.encode("utf-8"), title=title, course="人工智能")


def test_extract_headings_and_definitions():
    text = (
        "# 复习笔记\n\n## 一、基本概念\n\n人工智能是指让机器模拟人类智能的学科。\n"
        "过拟合是指模型在训练集表现好、测试集表现差的现象。\n\n## 二、其他\n\n机器学习使用数据训练模型。"
    )
    assert export.extract_headings(text) == ["复习笔记", "一、基本概念", "二、其他"]
    defs = export.extract_definitions(text)
    assert [d["term"] for d in defs] == ["人工智能", "过拟合"]
    assert defs[0]["definition"].startswith("让机器模拟人类智能")


def test_reconstruct_text_removes_chunk_overlap(conn):
    long_text = "。".join(f"第{i}条知识点内容用于测试切块重叠部分" for i in range(60)) + "。"
    doc = documents.add_document(conn, "long.txt", long_text.encode("utf-8"), title="长资料")
    assert doc["chunk_count"] > 1
    rebuilt = export.reconstruct_text(conn, doc["id"])
    assert rebuilt == long_text


def test_outline_markdown_and_docx(conn):
    from docx import Document

    doc = _add(
        conn,
        "# 复习笔记\n\n## 一、基本概念\n\n人工智能是指让机器模拟人类智能的学科。\n过拟合是指模型在训练集表现好、测试集表现差的现象。\n",
    )
    conn.execute(
        "INSERT INTO quizzes(document_id, title, source, created_at) VALUES (?,?,?,?)",
        (doc["id"], "自测卷", "template", "2026-12-17T10:00:00"),
    )
    quiz_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    conn.execute(
        "INSERT INTO questions(quiz_id, type, stem, options_json, answer, explanation, knowledge_tag) "
        "VALUES (?,?,?,?,?,?,?)",
        (quiz_id, "short", "请解释「人工智能」的含义。", "[]", "让机器模拟人类智能的学科", "摘自资料原文", "人工智能"),
    )
    qid = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    conn.execute("INSERT INTO wrong_questions(question_id, wrong_count, resolved, last_wrong_at) VALUES (?,?,?,?)",
                 (qid, 2, 0, "2026-12-17T10:01:00"))
    conn.commit()

    md = export.outline_markdown(conn, doc["id"])
    assert "# 《人工智能笔记》复习提纲" in md
    assert "课程：人工智能" in md
    assert "一、基本概念" in md
    assert "**人工智能**：" in md and "**过拟合**：" in md
    assert "错题回顾（1 题）" in md
    assert "累计答错：2 次" in md

    raw = export.outline_docx(conn, doc["id"])
    assert raw[:2] == b"PK"
    text = "\n".join(p.text for p in Document(io.BytesIO(raw)).paragraphs)
    assert "《人工智能笔记》复习提纲" in text
    assert "人工智能" in text and "错题回顾（1 题）" in text


def test_study_report_pdf(conn):
    from backend import quiz

    doc = _add(conn, "线性代数是指研究向量、矩阵和线性变换的数学分支。行列式是指由方阵元素按规则计算出的一个数值。")
    q = quiz.generate_quiz(conn, doc["id"], count=2)
    quiz.grade_attempt(conn, q["questions"][0]["id"], "不会", self_correct=False)
    raw = export.study_report_pdf(conn)
    assert raw[:5] == b"%PDF-" and len(raw) > 1500
