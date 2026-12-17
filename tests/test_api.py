# -*- coding: utf-8 -*-
from fastapi.testclient import TestClient


def make_client(tmp_path, monkeypatch):
    monkeypatch.setenv("ZHIXUE_DB", str(tmp_path / "api.db"))
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    from backend import main
    return TestClient(main.app)


def test_full_flow(tmp_path, monkeypatch):
    with make_client(tmp_path, monkeypatch) as c:
        assert c.get("/api/health").json()["status"] == "ok"

        r = c.post("/api/documents", files={"file": ("notes.txt", "机器学习是指从数据中学习规律的方法。过拟合是指训练集表现好测试集差的现象。".encode("utf-8"), "text/plain")},
                   data={"course": "人工智能", "title": "测试笔记"})
        assert r.status_code == 200, r.text
        doc = r.json()
        assert doc["chunk_count"] == 1

        assert len(c.get("/api/documents").json()["items"]) == 1

        r = c.post("/api/qa", json={"question": "什么是过拟合？"})
        assert r.status_code == 200
        body = r.json()
        assert body["mode"] == "retrieval" and body["citations"]
        assert len(c.get("/api/sessions").json()["items"]) == 1
        msgs = c.get(f"/api/sessions/{body['session_id']}").json()["messages"]
        assert len(msgs) == 2

        r = c.post("/api/quizzes", json={"document_id": doc["id"], "count": 2})
        assert r.status_code == 200, r.text
        q = r.json()
        assert q["source"] == "template" and len(q["questions"]) >= 1
        qid = q["questions"][0]["id"]

        hidden = c.get(f"/api/quizzes/{q['id']}").json()
        assert "answer" not in hidden["questions"][0]

        g = c.post("/api/attempts", json={"question_id": qid, "user_answer": "", "self_correct": False}).json()
        assert g["is_correct"] is False
        wrong = c.get("/api/wrong-questions").json()["items"]
        assert len(wrong) == 1 and wrong[0]["id"] == qid

        g2 = c.post("/api/attempts", json={"question_id": qid, "user_answer": "", "self_correct": True}).json()
        assert g2["resolved_from_wrong"] is False and g2["wrong_streak_remaining"] == 1
        wrong = c.get("/api/wrong-questions").json()["items"]
        assert len(wrong) == 1 and wrong[0]["streak_ok"] == 1 and wrong[0]["due"] is False

        s = c.get("/api/stats").json()
        assert s["attempts"] == 2 and s["accuracy"] == 50.0
        assert s["quizzes"] == 1 and len(s["trend"]) == 7
        assert s["trend"][-1]["total"] == 2 and s["trend"][-1]["correct"] == 1
        assert s["wrong_open"] == 1 and s["due_wrong"] == 0
        assert s["by_doc"][0]["total"] == 2 and s["by_doc"][0]["correct"] == 1

        g3 = c.post("/api/attempts", json={"question_id": qid, "user_answer": "", "self_correct": True}).json()
        assert g3["resolved_from_wrong"] is True
        assert c.get("/api/wrong-questions").json()["items"] == []
        s = c.get("/api/stats").json()
        assert s["attempts"] == 3 and s["accuracy"] == 66.7 and s["wrong_open"] == 0
        assert s["wrong_tags"] == []  # 错题已重做正确并移出

        # 再答错一次，错题知识点分布应出现该知识点
        c.post("/api/attempts", json={"question_id": qid, "user_answer": "", "self_correct": False})
        s = c.get("/api/stats").json()
        assert sum(t["count"] for t in s["wrong_tags"]) == 1
        assert s["due_wrong"] == 1

        # 只练错题
        rw = c.post("/api/quizzes", json={"wrong_only": True, "count": 5})
        assert rw.status_code == 200, rw.text
        assert rw.json()["source"] == "wrong" and len(rw.json()["questions"]) == 1
        # 错题重练卷里的副本题判分要回写到原错题：连续答对 2 次后原错题移出
        copy_q = rw.json()["questions"][0]
        g4 = c.post("/api/attempts", json={"question_id": copy_q["id"], "user_answer": "", "self_correct": True}).json()
        assert g4["in_wrong_book"] is True and g4["streak_ok"] == 1 and g4["resolved_from_wrong"] is False
        g5 = c.post("/api/attempts", json={"question_id": copy_q["id"], "user_answer": "", "self_correct": True}).json()
        assert g5["resolved_from_wrong"] is True
        assert c.get("/api/wrong-questions").json()["items"] == []
        assert c.post("/api/quizzes", json={"count": 5}).status_code == 400

        # 复习提纲导出：Markdown / Word / 错误参数 / 不存在的资料
        r = c.get(f"/api/export/{doc['id']}?format=md")
        assert r.status_code == 200 and r.headers["content-type"].startswith("text/markdown")
        assert "《测试笔记》复习提纲" in r.content.decode("utf-8")
        assert "正确答案" in r.content.decode("utf-8") or "暂无未解决的错题" in r.content.decode("utf-8")

        r = c.get(f"/api/export/{doc['id']}?format=docx")
        assert r.status_code == 200
        assert r.headers["content-type"].startswith("application/vnd.openxmlformats")
        assert r.content[:2] == b"PK"

        assert c.get(f"/api/export/{doc['id']}?format=pdf").status_code == 400
        assert c.get("/api/export/99999?format=md").status_code == 404

        # 学习报告 PDF
        r = c.get("/api/report/pdf")
        assert r.status_code == 200, r.text
        assert r.headers["content-type"].startswith("application/pdf") and r.content[:5] == b"%PDF-"

        # 资料详情（片段）、重建索引、粘贴文本导入、同名去重
        detail = c.get(f"/api/documents/{doc['id']}").json()
        assert detail["document"]["id"] == doc["id"] and len(detail["chunks"]) == doc["chunk_count"]
        assert c.post(f"/api/documents/{doc['id']}/reindex").json()["chunk_count"] == doc["chunk_count"]
        assert c.get("/api/documents/99999").status_code == 404
        r = c.post("/api/documents/text", json={"title": "粘贴笔记", "course": "测试", "content": "缓存是指把常用数据放在高速存储中的技术。"})
        assert r.status_code == 200, r.text
        pasted = r.json()
        assert c.post("/api/documents/text", json={"title": "粘贴笔记", "content": "另一份内容" * 10}).status_code == 400
        assert c.post("/api/documents/text", json={"title": "", "content": "x"}).status_code == 400

        # 数据库备份
        r = c.get("/api/backup")
        assert r.status_code == 200 and r.content[:15] == b"SQLite format 3"

        settings = c.put("/api/settings", json={"llm_model": "deepseek-chat", "llm_api_key": ""}).json()
        assert settings["configured"] is False

        # 本地大模型：本机地址无需 API Key 即视为已配置
        local = c.put("/api/settings", json={"llm_base_url": "http://127.0.0.1:11434/v1", "llm_model": "qwen2.5:3b"}).json()
        assert local["configured"] is True and local["is_local"] is True and local["has_key"] is False

        # 本机配置探测与模型推荐
        sysinfo = c.get("/api/system").json()
        assert sysinfo["ram_gb"] > 0 and sysinfo["cpu"] and sysinfo["models"]
        assert any(m["recommended"] for m in sysinfo["models"])
        assert all(m["pull_command"].startswith("ollama pull ") for m in sysinfo["models"])
        assert "local_servers" in sysinfo and "advice" in sysinfo

        assert c.delete(f"/api/documents/{doc['id']}").json()["ok"] is True
        assert [d["id"] for d in c.get("/api/documents").json()["items"]] == [pasted["id"]]
        assert c.delete(f"/api/documents/{doc['id']}").status_code == 404
        # 清空全部学习数据
        assert c.post("/api/data/clear").json()["ok"] is True
        assert c.get("/api/documents").json()["items"] == []
        assert c.get("/api/stats").json()["attempts"] == 0
