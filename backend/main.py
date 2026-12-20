# -*- coding: utf-8 -*-
"""鲸音学园 FastAPI 入口：API + 前端静态资源。"""
import json
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

from fastapi import FastAPI, File, Form, HTTPException, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import db, documents, export, hardware, llm, qa, quiz

BASE_DIR = Path(__file__).resolve().parent.parent
SAMPLES_DIR = BASE_DIR / "samples"
FRONTEND_DIST = BASE_DIR / "frontend" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    conn = db.get_conn()
    db.init_db(conn)
    conn.close()
    yield


app = FastAPI(title="鲸音学园 API", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


def conn_dep():
    conn = db.get_conn()
    try:
        yield conn
    finally:
        conn.close()


from fastapi import Depends  # noqa: E402

DB = Depends(conn_dep)


# ---------------- 模型 ----------------
class QAIn(BaseModel):
    question: str
    session_id: int | None = None


class QuizIn(BaseModel):
    document_id: int | None = None
    count: int = 5
    wrong_only: bool = False
    knowledge_tag: str | None = None


class TextDocIn(BaseModel):
    title: str
    course: str = ""
    content: str


class UrlDocIn(BaseModel):
    url: str
    title: str = ""
    course: str = ""


class AttemptIn(BaseModel):
    question_id: int
    user_answer: str = ""
    self_correct: bool | None = None


class SettingsIn(BaseModel):
    llm_base_url: str | None = None
    llm_model: str | None = None
    llm_api_key: str | None = None


class DailyGoalIn(BaseModel):
    goal: int = 20


# ---------------- 基础 ----------------
@app.get("/api/health")
def health(conn=DB):
    return {"status": "ok", "llm": llm.public_settings(conn)}


@app.get("/api/stats")
def stats(conn=DB):
    return quiz.stats(conn)


# ---------------- 资料库 ----------------
@app.get("/api/documents")
def documents_list(conn=DB):
    return {"items": documents.list_documents(conn)}


@app.post("/api/documents")
async def documents_upload(file: UploadFile = File(...), title: str = Form(""), course: str = Form(""),
                           conn=DB):
    filename = file.filename or "未命名"
    data = await file.read()
    if not data:
        raise HTTPException(400, "文件为空")
    try:
        doc = documents.add_document(conn, filename, data, title=title, course=course)
    except documents.DocumentError as e:
        raise HTTPException(400, str(e))
    return doc


@app.post("/api/documents/sample")
def documents_load_sample(conn=DB):
    if not SAMPLES_DIR.exists():
        raise HTTPException(404, "示例目录不存在")
    loaded, skipped = [], []
    for p in sorted(SAMPLES_DIR.iterdir()):
        if p.suffix.lower() not in documents.ALLOWED_EXTS:
            continue
        if documents.find_document_by_title(conn, p.stem):
            skipped.append(p.stem)
            continue
        doc = documents.add_document(conn, p.name, p.read_bytes(), title=p.stem, course="示例")
        loaded.append(doc)
    return {"loaded": loaded, "skipped": skipped}


@app.delete("/api/documents/{doc_id}")
def documents_delete(doc_id: int, conn=DB):
    if not documents.delete_document(conn, doc_id):
        raise HTTPException(404, "资料不存在")
    return {"ok": True}


@app.post("/api/documents/text")
def documents_add_text(body: TextDocIn, conn=DB):
    title = body.title.strip()
    content = body.content.strip()
    if not title:
        raise HTTPException(400, "请填写资料标题")
    if not content:
        raise HTTPException(400, "请粘贴资料内容")
    try:
        return documents.add_document(conn, f"{title}.txt", content.encode("utf-8"), title=title, course=body.course)
    except documents.DocumentError as e:
        raise HTTPException(400, str(e))


@app.post("/api/documents/url")
def documents_add_url(body: UrlDocIn, conn=DB):
    try:
        return documents.add_url_document(conn, body.url, title=body.title, course=body.course)
    except documents.DocumentError as e:
        raise HTTPException(400, str(e))


@app.get("/api/documents/{doc_id}")
def documents_get(doc_id: int, conn=DB):
    doc = documents.get_document(conn, doc_id)
    if not doc:
        raise HTTPException(404, "资料不存在")
    return {"document": doc, "chunks": documents.get_document_chunks(conn, doc_id),
            "toc": documents.document_toc(conn, doc_id)}


@app.post("/api/documents/{doc_id}/reindex")
def documents_reindex(doc_id: int, conn=DB):
    try:
        doc = documents.reindex_document(conn, doc_id)
    except documents.DocumentError as e:
        raise HTTPException(400, str(e))
    if not doc:
        raise HTTPException(404, "资料不存在")
    return doc


# ---------------- 问答 ----------------
@app.post("/api/qa")
def qa_ask(body: QAIn, conn=DB):
    try:
        return qa.answer(conn, body.question, body.session_id)
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.post("/api/qa/stream")
def qa_ask_stream(body: QAIn, conn=DB):
    if not (body.question or "").strip():
        raise HTTPException(400, "问题不能为空")

    def gen():
        try:
            for ev in qa.stream_answer(conn, body.question, body.session_id):
                yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n"
        except ValueError as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"
        except Exception as e:  # noqa: BLE001
            yield f"data: {json.dumps({'type': 'error', 'message': f'生成回答时出错：{e}'}, ensure_ascii=False)}\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.get("/api/sessions")
def sessions_list(conn=DB):
    return {"items": qa.list_sessions(conn)}


@app.get("/api/sessions/{session_id}")
def sessions_get(session_id: int, conn=DB):
    msgs = qa.get_messages(conn, session_id)
    if not msgs:
        row = conn.execute("SELECT id FROM qa_sessions WHERE id = ?", (session_id,)).fetchone()
        if not row:
            raise HTTPException(404, "会话不存在")
    return {"session_id": session_id, "messages": msgs}


@app.delete("/api/sessions/{session_id}")
def sessions_delete(session_id: int, conn=DB):
    if not qa.delete_session(conn, session_id):
        raise HTTPException(404, "会话不存在")
    return {"ok": True}


# ---------------- 自测 ----------------
@app.post("/api/quizzes")
def quizzes_create(body: QuizIn, conn=DB):
    try:
        if body.wrong_only or (body.knowledge_tag or "").strip():
            return quiz.generate_wrong_quiz(conn, body.count, body.knowledge_tag)
        if body.document_id is None:
            raise ValueError("请先选择一份资料")
        return quiz.generate_quiz(conn, body.document_id, body.count)
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.get("/api/quizzes")
def quizzes_list(conn=DB):
    return {"items": quiz.list_quizzes(conn)}


@app.get("/api/quizzes/{quiz_id}")
def quizzes_get(quiz_id: int, with_answer: bool = False, conn=DB):
    q = quiz.get_quiz(conn, quiz_id, with_answer=with_answer)
    if not q:
        raise HTTPException(404, "试卷不存在")
    return q


@app.post("/api/attempts")
def attempts_create(body: AttemptIn, conn=DB):
    try:
        return quiz.grade_attempt(conn, body.question_id, body.user_answer, body.self_correct)
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.get("/api/wrong-questions")
def wrong_list(conn=DB):
    return {"items": quiz.list_wrong_questions(conn)}


# ---------------- 闪卡 / 每日目标 ----------------
@app.get("/api/flashcards")
def flashcards_list(document_id: int | None = None, conn=DB):
    return {"items": quiz.flashcards(conn, document_id)}


@app.get("/api/flashcards/export")
def flashcards_export(document_id: int | None = None, conn=DB):
    csv_text = quiz.flashcards_csv(conn, document_id)
    filename = "鲸音学园-闪卡-Anki.csv"
    return Response(content=csv_text.encode("utf-8"), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"})


@app.put("/api/daily-goal")
def daily_goal_set(body: DailyGoalIn, conn=DB):
    return {"daily_goal": quiz.set_daily_goal(conn, body.goal)}


# ---------------- 复习提纲导出 ----------------
DOCX_MEDIA = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


@app.get("/api/export/{doc_id}")
def export_outline(doc_id: int, format: str = "md", conn=DB):
    if format not in ("md", "docx"):
        raise HTTPException(status_code=400, detail="仅支持导出 md 或 docx 格式")
    doc = documents.get_document(conn, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="资料不存在")
    if format == "md":
        body = export.outline_markdown(conn, doc_id).encode("utf-8")
        media = "text/markdown; charset=utf-8"
    else:
        body = export.outline_docx(conn, doc_id)
        media = DOCX_MEDIA
    filename = f"{doc['title']}-复习提纲.{format}"
    return Response(content=body, media_type=media,
                    headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"})


@app.get("/api/report/pdf")
def report_pdf(conn=DB):
    try:
        body = export.study_report_pdf(conn)
    except RuntimeError as e:
        raise HTTPException(500, str(e))
    filename = f"鲸音学园-学习报告-{datetime.now():%Y%m%d}.pdf"
    return Response(content=body, media_type="application/pdf",
                    headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"})


# ---------------- 数据管理 ----------------
@app.get("/api/backup")
def backup(conn=DB):
    data = db.backup_bytes(conn)
    filename = f"zhixue-backup-{datetime.now():%Y%m%d-%H%M}.db"
    return Response(content=data, media_type="application/octet-stream",
                    headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"})


@app.post("/api/data/clear")
def data_clear(conn=DB):
    db.clear_learning_data(conn)
    return {"ok": True}


# ---------------- 设置 ----------------
@app.get("/api/settings")
def settings_get(conn=DB):
    return llm.public_settings(conn)


@app.put("/api/settings")
def settings_put(body: SettingsIn, conn=DB):
    llm.save_settings(conn, body.llm_base_url, body.llm_model, body.llm_api_key)
    return llm.public_settings(conn)


@app.post("/api/settings/test")
def settings_test(conn=DB):
    cfg = llm.get_settings(conn)
    try:
        reply = llm.chat(cfg, [{"role": "user", "content": "请只回复：连接成功"}], temperature=0, max_tokens=20)
        return {"ok": True, "reply": reply[:50]}
    except llm.LLMError as e:
        return {"ok": False, "error": str(e)}


@app.get("/api/system")
def system_info(refresh: bool = False):
    """本机硬件配置、已运行的本地模型服务与适配的模型下载推荐。"""
    return hardware.system_report(refresh=refresh)


# ---------------- 前端静态资源 ----------------
if FRONTEND_DIST.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIST), html=True), name="frontend")
else:
    @app.get("/")
    def root():
        return {"message": "前端尚未构建：请在 frontend 目录执行 npm run build，开发时可用 npm run dev（5173 端口）"}
