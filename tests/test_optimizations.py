# -*- coding: utf-8 -*-
import io
import json
import sys
import zipfile

import pytest
from fastapi.testclient import TestClient

from backend import documents, llm, qa, quiz, retrieval


def make_client(tmp_path, monkeypatch):
    monkeypatch.setenv("ZHIXUE_DB", str(tmp_path / "opt.db"))
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    from backend import main
    return TestClient(main.app)


def _xlsx_bytes() -> bytes:
    ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    shared = f'<sst xmlns="{ns}"><si><t>姓名</t></si><si><t>成绩</t></si></sst>'
    sheet = (f'<worksheet xmlns="{ns}"><sheetData>'
             f'<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c></row>'
             f'<row r="2"><c r="A2" t="inlineStr"><is><t>小明</t></is></c><c r="B2"><v>95</v></c></row>'
             f'</sheetData></worksheet>')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("xl/sharedStrings.xml", shared)
        zf.writestr("xl/worksheets/sheet1.xml", sheet)
    return buf.getvalue()


def test_xlsx_extract_without_openpyxl():
    text = documents.extract_text("成绩.xlsx", _xlsx_bytes())
    assert "姓名 | 成绩" in text and "小明 | 95" in text


def test_url_document_import(conn, monkeypatch):
    class FakeResp:
        status_code = 200
        encoding = "utf-8"
        content = ("<html><head><title>机器学习讲义</title><style>.x{}</style></head><body>"
                   "<h1>过拟合</h1><p>过拟合是指训练集表现好、测试集表现差的现象。</p>"
                   "<script>var x=1</script></body></html>").encode("utf-8")

    def fake_get(url, **kwargs):
        assert url.startswith("https://")
        return FakeResp()

    import httpx
    monkeypatch.setattr(httpx, "get", fake_get)
    doc = documents.add_url_document(conn, "https://example.com/ml", course="人工智能")
    assert doc["title"] == "机器学习讲义" and doc["chunk_count"] == 1
    chunks = documents.get_document_chunks(conn, doc["id"])
    assert "过拟合" in chunks[0]["text"] and "var x" not in chunks[0]["text"]
    with pytest.raises(documents.DocumentError):
        documents.add_url_document(conn, "ftp://example.com/x")


def test_image_ocr_reports_missing_optional_dependency(monkeypatch):
    monkeypatch.setitem(sys.modules, "rapidocr_onnxruntime", None)
    with pytest.raises(documents.DocumentError) as ei:
        documents.extract_text("scan.png", b"not-an-image")
    assert "OCR" in str(ei.value) and "rapidocr" in str(ei.value)


def test_hybrid_retrieval_fields(conn):
    documents.add_document(conn, "notes.md", "机器学习是指从数据中学习规律的方法。过拟合是指训练集表现好测试集差的现象。".encode("utf-8"), title="notes")
    hits = retrieval.search(conn, "如何防止过拟合？")
    assert hits and "过拟合" in hits[0]["text"]
    assert hits[0]["method"] == "hybrid" and hits[0]["score"] >= 0
    assert "bm25" in hits[0] and "vector" in hits[0]
    assert retrieval.search(conn, "zzzzqqqq") == []


def test_cloze_generation_and_auto_grading(conn):
    text = ("机器学习是指从数据中学习规律的方法。过拟合是指训练集表现好测试集差的现象。"
            "正则化是指在损失函数中加入惩罚项来抑制过拟合的方法。交叉验证是指把数据划分多份轮流验证的方法。"
            "梯度下降是指沿负梯度方向迭代更新参数的方法。")
    doc = documents.add_document(conn, "ml.txt", text.encode("utf-8"), title="ml")
    q = quiz.generate_quiz(conn, doc["id"], count=8)
    assert any(x["type"] == "cloze" for x in q["questions"])
    full = quiz.get_quiz(conn, q["id"], with_answer=True)
    cloze = next(x for x in full["questions"] if x["type"] == "cloze")
    bad = quiz.grade_attempt(conn, cloze["id"], "随便写一个错误答案")
    assert bad["is_correct"] is False
    good = quiz.grade_attempt(conn, cloze["id"], cloze["answer"])
    assert good["is_correct"] is True


def test_flashcards_goal_heatmap_and_stats(conn):
    text = ("机器学习是指从数据中学习规律的方法。过拟合是指训练集表现好测试集差的现象。"
            "正则化是指在损失函数中加入惩罚项来抑制过拟合的方法。")
    doc = documents.add_document(conn, "ml.txt", text.encode("utf-8"), title="机器学习")
    cards = quiz.flashcards(conn, doc["id"])
    assert cards and cards[0]["term"] and cards[0]["definition"]
    csv_text = quiz.flashcards_csv(conn)
    assert csv_text.startswith("\ufeffFront,Back,Tags") and "机器学习" in csv_text
    assert quiz.set_daily_goal(conn, 35) == 35
    s = quiz.stats(conn)
    assert len(s["heatmap"]) == 84 and s["daily_goal"] == 35
    assert "tag_accuracy" in s and "today_attempts" in s and "streak_days" in s


def test_streaming_fallback_and_llm(tmp_path, monkeypatch):
    with make_client(tmp_path, monkeypatch) as c:
        c.post("/api/documents", files={"file": ("notes.txt", "过拟合是指训练集表现好测试集差的现象。".encode("utf-8"), "text/plain")},
               data={"title": "笔记"})

        def parse(resp):
            events = [json.loads(line[6:]) for line in resp.text.splitlines() if line.startswith("data: ")]
            return events

        # 无 Key：降级为检索片段，仍以流式事件返回
        r = c.post("/api/qa/stream", json={"question": "什么是过拟合？"})
        assert r.status_code == 200 and r.headers["content-type"].startswith("text/event-stream")
        ev = parse(r)
        assert [e["type"] for e in ev][0] == "meta" and ev[-1]["type"] == "done"
        assert ev[-1]["mode"] == "retrieval" and "过拟合" in ev[-1]["answer"]
        sid = ev[-1]["session_id"]
        msgs = c.get(f"/api/sessions/{sid}").json()["messages"]
        assert len(msgs) == 2

        # 有 Key：逐段产出 delta 并保存完整回答
        cfg = {"llm_base_url": "https://api.deepseek.com/v1", "llm_model": "deepseek-chat", "llm_api_key": "sk-test"}
        monkeypatch.setattr(qa.llm, "get_settings", lambda conn: cfg)
        monkeypatch.setattr(qa, "rewrite_query", lambda cfg, question: "过拟合")
        monkeypatch.setattr(qa.llm, "chat_stream", lambda *a, **kw: iter(["过拟合是", "训练集好测试集差。"]))
        r = c.post("/api/qa/stream", json={"question": "什么是过拟合？", "session_id": sid})
        ev = parse(r)
        deltas = [e["text"] for e in ev if e["type"] == "delta"]
        assert deltas == ["过拟合是", "训练集好测试集差。"]
        assert ev[-1]["mode"] == "llm" and ev[-1]["answer"] == "过拟合是训练集好测试集差。"
        msgs = c.get(f"/api/sessions/{sid}").json()["messages"]
        assert len(msgs) == 4 and msgs[-1]["mode"] == "llm"

        # 流中途失败：回退为检索片段并带上错误信息
        def boom(*a, **kw):
            yield "部分"
            raise llm.LLMError("timeout")
        monkeypatch.setattr(qa.llm, "chat_stream", boom)
        r = c.post("/api/qa/stream", json={"question": "什么是过拟合？"})
        ev = parse(r)
        assert ev[-1]["mode"] == "retrieval" and "大模型调用失败" in ev[-1]["answer"]


def test_new_api_endpoints(tmp_path, monkeypatch):
    with make_client(tmp_path, monkeypatch) as c:
        doc = c.post("/api/documents", files={"file": ("ml.txt", "机器学习是指从数据中学习规律的方法。过拟合是指训练集表现好测试集差的现象。正则化是指在损失函数中加入惩罚项来抑制过拟合的方法。".encode("utf-8"), "text/plain")},
                     data={"title": "机器学习"}).json()
        detail = c.get(f"/api/documents/{doc['id']}").json()
        assert "toc" in detail
        assert c.get("/api/flashcards").json()["items"]
        r = c.get("/api/flashcards/export")
        assert r.status_code == 200 and "Front,Back,Tags" in r.text
        assert c.put("/api/daily-goal", json={"goal": 30}).json()["daily_goal"] == 30
        assert c.get("/api/stats").json()["daily_goal"] == 30
        assert c.post("/api/documents/url", json={"url": "not a url"}).status_code == 400
