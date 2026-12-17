# -*- coding: utf-8 -*-
"""把一份资料的要点自动整理成复习提纲，并导出为 Markdown / Word。"""
import io
import json
import re
import sqlite3
from datetime import datetime
from pathlib import Path

from . import documents

# 定义句：<术语>(是指|指的是|定义为|称为|叫做)<释义…>
DEF_RE = re.compile(
    r"([\u4e00-\u9fffA-Za-z][\u4e00-\u9fffA-Za-z0-9·\s]{1,14}?)(?:是指|指的是|定义为|称为|叫做)([^。；\n]{6,90})"
)
HEADING_RE = re.compile(r"^(?:#{1,4}\s+(.+?)\s*$|([一二三四五六七八九十]+、\s*\S.{0,38})$)")

TYPE_LABEL = {"choice": "选择题", "short": "简答题"}
LETTERS = "ABCDEF"


def _doc(conn: sqlite3.Connection, doc_id: int) -> dict:
    doc = documents.get_document(conn, doc_id)
    if not doc:
        raise ValueError("资料不存在")
    return doc


def reconstruct_text(conn: sqlite3.Connection, doc_id: int) -> str:
    """按顺序拼接片段，并去掉相邻片段间的重叠部分。"""
    rows = conn.execute("SELECT text FROM chunks WHERE document_id = ? ORDER BY seq", (doc_id,)).fetchall()
    out = ""
    for r in rows:
        t = r["text"]
        if not out:
            out = t
            continue
        k = min(len(out), len(t), documents.CHUNK_OVERLAP)
        while k > 0 and not out.endswith(t[:k]):
            k -= 1
        out += t[k:]
    return out


def extract_headings(text: str) -> list[str]:
    out: list[str] = []
    for line in text.splitlines():
        m = HEADING_RE.match(line.strip())
        if m:
            h = (m.group(1) or m.group(2) or "").strip()
            if h and h not in out:
                out.append(h)
    return out


def extract_definitions(text: str) -> list[dict]:
    seen: set[str] = set()
    out: list[dict] = []
    for m in DEF_RE.finditer(text):
        term = re.split(r"[。；\n！？，,]", m.group(1))[-1].strip()
        definition = m.group(2).strip()
        if not term or len(term) > 16 or term in seen:
            continue
        seen.add(term)
        out.append({"term": term, "definition": definition})
    return out


def _wrong_questions(conn: sqlite3.Connection, doc_id: int) -> list[dict]:
    rows = conn.execute(
        "SELECT q.*, w.wrong_count FROM wrong_questions w JOIN questions q ON q.id = w.question_id "
        "JOIN quizzes qz ON qz.id = q.quiz_id WHERE w.resolved = 0 AND qz.document_id = ? "
        "ORDER BY w.wrong_count DESC, q.id",
        (doc_id,),
    ).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["options"] = json.loads(d.pop("options_json", None) or "[]")
        out.append(d)
    return out


def build_outline(conn: sqlite3.Connection, doc_id: int) -> dict:
    doc = _doc(conn, doc_id)
    text = reconstruct_text(conn, doc_id)
    return {
        "doc": doc,
        "headings": extract_headings(text),
        "definitions": extract_definitions(text),
        "wrong": _wrong_questions(conn, doc_id),
    }


def _wrong_answer(q: dict) -> str:
    if q["type"] == "choice":
        idx = LETTERS.find((q["answer"] or "").upper()[:1])
        opt = q["options"][idx] if 0 <= idx < len(q["options"]) else ""
        return f"{q['answer']}. {opt}".strip()
    return q["answer"]


def outline_markdown(conn: sqlite3.Connection, doc_id: int) -> str:
    o = build_outline(conn, doc_id)
    doc = o["doc"]
    lines = [f"# 《{doc['title']}》复习提纲", ""]
    meta = [f"课程：{doc['course']}" if doc.get("course") else "", f"生成时间：{datetime.now():%Y-%m-%d %H:%M}"]
    lines += ["> " + " ｜ ".join(x for x in meta if x) + " ｜ 由「智学小助」自动整理", ""]

    lines += ["## 一、资料结构", ""]
    if o["headings"]:
        lines += [f"{i}. {h}" for i, h in enumerate(o["headings"], 1)]
    else:
        lines.append("（资料中未识别到明显的章节标题。）")
    lines.append("")

    lines += [f"## 二、核心概念与定义（{len(o['definitions'])} 条）", ""]
    if o["definitions"]:
        lines += [f"- **{d['term']}**：{d['definition']}。" for d in o["definitions"]]
    else:
        lines.append("（未从资料中识别出明确的定义句。）")
    lines.append("")

    lines += [f"## 三、错题回顾（{len(o['wrong'])} 题）", ""]
    if o["wrong"]:
        for i, q in enumerate(o["wrong"], 1):
            tag = f" · 知识点：{q['knowledge_tag']}" if q.get("knowledge_tag") else ""
            lines.append(f"{i}. 【{TYPE_LABEL.get(q['type'], q['type'])}{tag}】{q['stem']}")
            lines.append(f"   - 正确答案：{_wrong_answer(q)}")
            if q.get("explanation"):
                lines.append(f"   - 解析：{q['explanation']}")
            lines.append(f"   - 累计答错：{q['wrong_count']} 次")
    else:
        lines.append("本资料暂无未解决的错题。")
    lines.append("")
    return "\n".join(lines)


def _style_run(run, size: float = 10.5, bold: bool = False, color: tuple | None = None, name: str = "微软雅黑"):
    from docx.oxml.ns import qn
    from docx.shared import Pt, RGBColor

    run.font.name = name
    run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = RGBColor(*color)
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), name)


def outline_docx(conn: sqlite3.Connection, doc_id: int) -> bytes:
    from docx import Document

    o = build_outline(conn, doc_id)
    doc_data = o["doc"]
    d = Document()
    primary = (0x1D, 0x4E, 0xD8)
    dark = (0x33, 0x33, 0x33)
    muted = (0x88, 0x80, 0x78)

    p = d.add_paragraph()
    _style_run(p.add_run(f"《{doc_data['title']}》复习提纲"), size=20, bold=True, color=primary)
    meta = [f"课程：{doc_data['course']}" if doc_data.get("course") else "", f"生成时间：{datetime.now():%Y-%m-%d %H:%M}"]
    p = d.add_paragraph()
    _style_run(p.add_run(" ｜ ".join(x for x in meta if x) + " ｜ 由「智学小助」自动整理"), size=9, color=muted)

    def heading(text: str):
        p = d.add_paragraph()
        p.paragraph_format.space_before = None
        _style_run(p.add_run(text), size=13, bold=True, color=dark)

    heading("一、资料结构")
    if o["headings"]:
        for i, h in enumerate(o["headings"], 1):
            _style_run(d.add_paragraph().add_run(f"{i}. {h}"), color=dark)
    else:
        _style_run(d.add_paragraph().add_run("（资料中未识别到明显的章节标题。）"), color=muted)

    heading(f"二、核心概念与定义（{len(o['definitions'])} 条）")
    if o["definitions"]:
        for defn in o["definitions"]:
            p = d.add_paragraph()
            _style_run(p.add_run(f"◆ {defn['term']}："), bold=True, color=primary)
            _style_run(p.add_run(defn["definition"] + "。"), color=dark)
    else:
        _style_run(d.add_paragraph().add_run("（未从资料中识别出明确的定义句。）"), color=muted)

    heading(f"三、错题回顾（{len(o['wrong'])} 题）")
    if o["wrong"]:
        for i, q in enumerate(o["wrong"], 1):
            tag = f" · 知识点：{q['knowledge_tag']}" if q.get("knowledge_tag") else ""
            _style_run(
                d.add_paragraph().add_run(f"{i}. 【{TYPE_LABEL.get(q['type'], q['type'])}{tag}】{q['stem']}"),
                bold=True, color=dark,
            )
            _style_run(d.add_paragraph().add_run(f"正确答案：{_wrong_answer(q)}"), color=dark)
            if q.get("explanation"):
                _style_run(d.add_paragraph().add_run(f"解析：{q['explanation']}"), color=dark)
            _style_run(d.add_paragraph().add_run(f"累计答错：{q['wrong_count']} 次"), size=9, color=muted)
    else:
        _style_run(d.add_paragraph().add_run("本资料暂无未解决的错题。"), color=muted)

    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


CJK_FONTS = [Path(r"C:\Windows\Fonts\simhei.ttf"), Path("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc")]


def _cjk_font() -> Path:
    for p in CJK_FONTS:
        if p.exists():
            return p
    raise RuntimeError("未找到可用的中文字体，无法导出 PDF 学习报告")


def study_report_pdf(conn: sqlite3.Connection) -> bytes:
    """把学习统计、按资料正确率、近 7 天趋势与待复习错题排版成 PDF 学习报告。"""
    from fpdf import FPDF

    from . import quiz

    s = quiz.stats(conn)
    wrong = quiz.list_wrong_questions(conn)
    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_page()
    pdf.add_font("CJK", "", str(_cjk_font()))
    blue = (37, 99, 235)
    dark = (27, 42, 74)
    muted = (100, 120, 154)

    def title(text: str, size: int = 18, color=dark, lh: int = 10, bold: bool = False):
        pdf.set_text_color(*color)
        pdf.set_font("CJK", size=size)
        pdf.multi_cell(0, lh, text, new_x="LMARGIN", new_y="NEXT")

    def heading(text: str):
        pdf.ln(4)
        title(text, size=13, color=blue, lh=9)
        pdf.set_draw_color(191, 219, 254)
        y = pdf.get_y()
        pdf.line(14, y, 196, y)
        pdf.ln(2)

    def body(text: str, size: int = 10.5, color=dark):
        title(text, size=size, color=color, lh=7)

    pdf.set_fill_color(37, 99, 235)
    pdf.rect(0, 0, 210, 6, style="F")
    pdf.ln(6)
    title("智学小助 · 学习报告", size=20, color=blue, lh=12)
    body(f"生成时间：{datetime.now():%Y-%m-%d %H:%M} ｜ 由「智学小助」根据本地学习数据自动生成", size=9, color=muted)

    heading("一、学习概览")
    body(f"学习资料：{s['documents']} 份 ｜ 知识片段：{s['chunks']} 段 ｜ 问答会话：{s['sessions']} 个 ｜ 自测卷：{s['quizzes']} 套")
    body(f"累计答题：{s['attempts']} 次 ｜ 答对：{s['correct']} 次 ｜ 正确率：{s['accuracy']}%")
    body(f"待复习错题：{s['wrong_open']} 题（其中今日待复习 {s.get('due_wrong', 0)} 题）")

    heading("二、按资料学习情况")
    by_doc = [d for d in s.get("by_doc", []) if d["total"] > 0]
    if by_doc:
        pdf.set_font("CJK", size=10)
        pdf.set_text_color(*muted)
        pdf.cell(100, 8, "资料名称", border="B")
        pdf.cell(28, 8, "答题次数", border="B", align="C")
        pdf.cell(24, 8, "答对", border="B", align="C")
        pdf.cell(30, 8, "正确率", border="B", align="C", new_x="LMARGIN", new_y="NEXT")
        for d in by_doc:
            pdf.set_text_color(*dark)
            name = d["title"] if len(d["title"]) <= 28 else d["title"][:27] + "…"
            pdf.cell(100, 8, name)
            pdf.cell(28, 8, str(d["total"]), align="C")
            pdf.cell(24, 8, str(d["correct"]), align="C")
            pdf.cell(30, 8, f"{d['accuracy']}%", align="C", new_x="LMARGIN", new_y="NEXT")
    else:
        body("暂无答题记录。", color=muted)

    heading("三、近 7 天答题趋势")
    for t in s["trend"]:
        bar = "█" * t["total"] if t["total"] else "—"
        body(f"{t['date']}　答题 {t['total']:>2} 次，答对 {t['correct']} 次　{bar}")

    heading("四、错题知识点分布")
    if s["wrong_tags"]:
        for t in s["wrong_tags"]:
            body(f"· {t['tag']}：{t['count']} 题")
    else:
        body("暂无未解决的错题。", color=muted)

    heading(f"五、待复习错题（{len(wrong)} 题）")
    if wrong:
        for i, q in enumerate(wrong, 1):
            tag = q.get("knowledge_tag") or "未标注"
            body(f"{i}. [{tag}] {q['stem']}", size=10.5)
            if q.get("streak_ok", 0):
                plan = f"已连对 {q.get('streak_ok', 0)}/2 次，下次复习：{q['next_review_at'][:10]}"
            elif q.get("next_review_at"):
                plan = f"间隔复习：{q['next_review_at'][:10]} 再练一次"
            else:
                plan = "今日待复习，连续答对 2 次后移出错题本"
            body(f"   参考答案：{str(q['answer'])[:90]}　（{plan}）", size=9, color=muted)
    else:
        body("错题本已清空，继续保持！", color=muted)

    pdf.ln(6)
    body("—— 报告结束 · 智学小助 ——", size=9, color=muted)
    return bytes(pdf.output())
