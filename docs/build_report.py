# -*- coding: utf-8 -*-
"""以课程设计报告模板为底稿，生成《人工智能技术与应用课程设计报告-鲸音学园.docx》。"""
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

PROJECT = Path(__file__).resolve().parent.parent
SHOTS = PROJECT / "docs" / "screenshots"
DESKTOP = Path.home() / "Desktop"
TEMPLATE = DESKTOP / "人工智能技术与应用课程设计报告（模版）.docx"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else DESKTOP / "人工智能技术与应用课程设计报告-鲸音学园.docx"

BODY_PT = 12
NOTE_PT = 10.5
GRAY = (0x59, 0x59, 0x59)


def style_run(run, size=BODY_PT, bold=False, name="宋体", color=None):
    run.font.name = name
    run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = RGBColor(*color)
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), name)


def find_para(doc, text):
    for p in doc.paragraphs:
        if p.text.strip() == text:
            return p
    raise KeyError(f"模板中找不到段落：{text}")


def replace_text(p, text):
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    style_run(p.add_run(text), size=BODY_PT, bold=False)


class Cursor:
    """在某个段落/表格元素之后顺序插入内容。"""

    def __init__(self, doc, anchor):
        self.doc = doc
        self.el = anchor._p if hasattr(anchor, "_p") else anchor._tbl

    def _place(self, el):
        self.el.addnext(el)
        self.el = el

    def h(self, text, size=14):
        p = self.doc.add_paragraph()
        style_run(p.add_run(text), size=size, bold=True)
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(3)
        self._place(p._p)

    def p(self, text):
        p = self.doc.add_paragraph()
        style_run(p.add_run(text))
        pf = p.paragraph_format
        pf.line_spacing = 1.5
        pf.space_after = Pt(0)
        pf.first_line_indent = Pt(24)
        self._place(p._p)

    def item(self, text):
        p = self.doc.add_paragraph()
        style_run(p.add_run(text))
        pf = p.paragraph_format
        pf.line_spacing = 1.5
        pf.space_after = Pt(0)
        pf.left_indent = Pt(24)
        pf.first_line_indent = Pt(0)
        self._place(p._p)

    def img(self, path, caption, width_cm=14.0):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(6)
        p.add_run().add_picture(str(path), width=Cm(width_cm))
        self._place(p._p)
        c = self.doc.add_paragraph()
        c.alignment = WD_ALIGN_PARAGRAPH.CENTER
        style_run(c.add_run(caption), size=NOTE_PT, color=GRAY)
        self._place(c._p)

    def table(self, headers, rows, widths, caption=None, size=NOTE_PT):
        if caption:
            c = self.doc.add_paragraph()
            c.alignment = WD_ALIGN_PARAGRAPH.CENTER
            c.paragraph_format.space_before = Pt(6)
            style_run(c.add_run(caption), size=NOTE_PT, bold=True, color=GRAY)
            self._place(c._p)
        t = self.doc.add_table(rows=1 + len(rows), cols=len(headers))
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        for j, text in enumerate(headers):
            cell = t.rows[0].cells[j]
            cell.text = ""
            style_run(cell.paragraphs[0].add_run(text), size=size, bold=True)
        for i, row in enumerate(rows, 1):
            for j, text in enumerate(row):
                cell = t.rows[i].cells[j]
                cell.text = ""
                style_run(cell.paragraphs[0].add_run(str(text)), size=size)
        for row in t.rows:
            for j, w in enumerate(widths):
                row.cells[j].width = Cm(w)
        self._place(t._tbl)
        spacer = self.doc.add_paragraph()
        style_run(spacer.add_run(""), size=4)
        self._place(spacer._p)


def build():
    doc = Document(str(TEMPLATE))

    # ---------- 封面加副标题 ----------
    title = find_para(doc, "AI技术与应用(课程设计报告)")
    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    style_run(sub.add_run("——基于检索增强生成（RAG）的课程学习助手“鲸音学园”"), size=16, bold=True)
    title._p.addnext(sub._p)

    # ---------- 1 项目概述 ----------
    c = Cursor(doc, find_para(doc, "1.1项目背景与设计目的"))
    c.p("随着人工智能与大语言模型技术的快速发展，大模型已经具备较强的自然语言理解、总结与生成能力。"
        "但在课程学习场景中，直接使用通用大模型仍存在两个问题：一是模型并不了解本校课程的具体教材与复习资料，"
        "回答容易脱离资料甚至产生“幻觉”；二是通用对话工具缺少与“资料—练习—错题—复习”学习闭环配套的功能，"
        "学生面对成堆的 PDF、Word 和 Markdown 复习资料时，仍然需要自己划重点、整理提纲和出题自测。")
    c.p("本课程设计以《人工智能技术与应用》课程所学知识为基础，设计并实现了“鲸音学园”——一个面向大学生课程复习的本地 AI 学习助手"
        "（AI 智能体综合应用设计方向）。项目把检索增强生成（RAG）、提示词工程、文本切块与全文检索、大模型输出解析、"
        "全栈 Web 开发、本地数据库设计等知识点综合运用在一个完整可运行的小型软件系统中。")
    c.p("设计目的主要有五点：（1）把课程资料上传后自动切块并建立索引，让回答和出题都有资料依据；（2）结合大模型生成带出处的回答与自测题，"
        "并保证在未配置 API Key 时依然可以离线演示（首次进入时优先引导配置 Key，也可一键跳过）；（3）用“错题本间隔复习—学习报告—复习提纲与 PDF 导出”形成完整学习闭环；"
        "（4）引入同学们熟悉的“大肥鱼（鲸鱼娘）”虚拟形象作为学习伙伴，以 Live2D 实时渲染并为界面换上统一的海洋蓝主题，提高学习的陪伴感与趣味性；"
        "（5）以原生桌面窗口而非浏览器标签页的形式运行，更接近日常软件的使用体验。项目采用前后端分离架构与本地 SQLite 数据库，"
        "双击一键脚本或运行打包后的 exe 即可在独立应用窗口中运行。")

    c = Cursor(doc, find_para(doc, "1.2项目主要功能简介"))
    c.p("“鲸音学园”是一个前后端分离、以原生桌面窗口运行的全栈应用，包含以下主要功能：")
    c.item("（1）资料库：支持上传 PDF、Word（.docx）、PowerPoint（.pptx）、TXT、Markdown 格式的课程资料，可一次选择多个文件批量上传，也可粘贴文本导入；"
           "自动提取文字、按标题与句子边界切块（每块约 500 字、相邻块重叠 80 字）并建立 SQLite FTS5 索引；同名或同内容资料自动去重；"
           "可查看每份资料的切块内容、重建索引或删除；内置两份示例复习资料可一键加载。")
    c.item("（2）智能问答：先用自建的中文二元分词与 FTS5 全文检索（bm25 排序，LIKE 模糊匹配兜底）从资料中找出最相关的 5 个片段；"
           "配置大模型时会先把口语化问题改写为检索关键词以提高召回，再按“只依据片段回答、用 [编号] 标注出处、资料中没有就说不知道”的提示词生成答案；"
           "未配置大模型时自动降级为“检索摘录”模式。每条引用可点击“查看原文”直接跳到资料库对应片段并高亮，支持多轮会话历史。")
    c.item("（3）在线自测：按所选资料生成自测卷。配置大模型时由大模型输出 JSON 格式的题目（4 选 1 选择题 + 简答题 + 答案 + 解析）；"
           "未配置时降级为模板出题，从资料中的“×× 是指……”定义句抽取定义内容，并利用其他知识点的定义句作干扰项生成 4 选 1 选择题，其余生成简答题。"
           "作答前接口不下发答案，提交后自动判分并给出参考答案与解析；还提供“错题专项练习”，可按知识点范围从错题本组一套重练卷。")
    c.item("（4）错题本与间隔复习：答错的题自动收入错题本；连续答对 2 次才会移出错题本，未移出时按 1 / 3 / 7 天的节奏安排下次复习，"
           "首页与学习报告提示今日到期错题数；支持在错题本内重做或一键“只练错题”。")
    c.item("（5）学习报告：统计累计答题数、正确率、自测卷数、待复习与今日到期错题数，并用纯 SVG 图表绘制正确率环形图、近 7 天答题趋势柱状图、"
           "错题知识点分布条形图与按资料统计表；支持一键导出 PDF 学习报告（含复习计划）。")
    c.item("（6）复习提纲导出：按所选资料自动整理章节结构、核心概念定义和错题回顾，一键导出为 Markdown（.md）或 Word（.docx）文档，"
           "可直接打印或继续编辑。")
    c.item("（7）大肥鱼（鲸鱼娘）虚拟形象：采用 Live2D Cubism 4 模型实时渲染的鲸鱼娘学习伙伴，会眨眼、呼吸并随鼠标视线转动，说话时嘴巴随气泡做口型张合；"
           "在思考、答对、答错、出错等状态切换问号 / 开心 / 星星眼 / 流汗表情与气泡提示，待机时偶尔吐泡泡；首页大图展示、其余页面右下角常驻悬浮，可点击互动；"
           "Live2D 加载失败时退回静态鲸鱼娘立绘，并可在设置中关闭吉祥物。")
    c.item("（8）系统设置与数据管理：在应用内配置任意 OpenAI 兼容接口的 Base URL、模型名与 API Key 并测试连接，密钥只保存在本机 SQLite 数据库中；"
           "提供导出 SQLite 数据库备份与清空全部学习数据（保留大模型设置）功能。")
    c.item("（9）原生桌面窗口：通过 pywebview + Edge WebView2 以独立应用窗口运行（带标题栏与最小化 / 最大化 / 关闭），"
           "内置后端自动选择空闲端口，适配 Windows 高 DPI 缩放；另提供使用鲸鱼娘图标的 PyInstaller 打包 exe 便携版，无需安装 Python 与 Node。")
    c.item("（10）首次启动 API Key 引导：进入界面时优先弹出配置弹窗，可填入 Key 立即启用大模型，也可“暂不配置，先跳过”，"
           "弹窗中附有直达 DeepSeek 开放平台获取 Key 的链接，每个会话只提示一次，不打扰后续使用。")

    # ---------- 2 总体设计与实现 ----------
    c = Cursor(doc, find_para(doc, "2.1 各功能实现过程"))
    c.p("系统采用前后端分离的 C/S 架构：前端使用 React 18 + Vite 构建单页应用，由后端托管构建产物；后端使用 Python 3.12 + FastAPI "
        "提供 RESTful 接口；数据存储使用本地 SQLite 数据库（data/zhixue.db，含 FTS5 全文索引）；大模型调用通过 httpx 直连 "
        "OpenAI 兼容的 /chat/completions 接口；桌面外壳使用 pywebview 6 调用系统 WebView2 呈现界面，虚拟形象使用 Live2D Cubism 4 模型"
        "配合 PIXI.js 与 pixi-live2d-display 渲染。主要技术选型如表 2-1 所示。")
    c.table(
        ["层次", "技术 / 库", "用途"],
        [
            ["前端", "React 18 + Vite", "单页应用与构建打包"],
            ["前端", "手写 CSS（海洋蓝主题）+ 内联 SVG", "界面样式与统计图表"],
            ["虚拟形象", "Live2D Cubism 4 + PIXI.js 6 + pixi-live2d-display", "鲸鱼娘模型的加载、渲染与表情参数控制"],
            ["桌面窗口", "pywebview 6（WinForms + WebView2）+ PyInstaller", "原生应用窗口、DPI 适配与 exe 打包"],
            ["后端", "Python 3.12 + FastAPI + Uvicorn", "REST API 与静态资源托管"],
            ["数据", "SQLite + FTS5 全文索引", "本地数据持久化与全文检索"],
            ["文件处理", "pypdf、python-docx、python-pptx、fpdf2", "PDF / Word / PPT 文本抽取、Word 提纲与 PDF 报告导出"],
            ["大模型", "httpx（OpenAI 兼容协议）", "问答、出题等生成式能力"],
        ["测试", "pytest + FastAPI TestClient、Vitest + Testing Library", "后端 38 个 + 前端 20 个自动化测试用例"],
        ],
        widths=[2.4, 5.4, 7.2],
        caption="表 2-1 系统技术选型",
    )

    c.h("2.1.1 资料库模块")
    c.p("后端 documents.py 负责文件解析与入库。上传接口接收 multipart 文件（限制 20MB），按扩展名抽取文字：txt/md 依次用 utf-8-sig、utf-8、gb18030 解码；"
        "PDF 用 pypdf 逐页提取；Word 用 python-docx 读取段落与表格；PowerPoint 用 python-pptx 读取幻灯片文本框与表格。随后 clean_text 清理多余空白与空行，"
        "正文保存到 documents.raw_text 并计算 sha256 摘要用于去重：内容相同或标题相同的资料返回“已存在，无需重复上传”。"
        "chunk_text 采用原文滑动窗口切块（目标 500 字，相邻块重叠 80 字）：优先在窗口后半段最近的标题（Markdown 的 # 标题、“第X章”、“一、”等）处断开，"
        "否则在句末标点或换行处断开，避免把一句话从中间截断。每个片段写入 chunks 表，同时把 retrieval.tokenize 生成的词项写入 chunks_fts 虚表；"
        "“重建索引”会用保存的原文重新切块并替换旧片段。删除资料时在同一事务中级联删除该资料的片段、索引词项、自测卷、题目、作答记录和错题记录。"
        "除文件上传外还支持粘贴文本导入（POST /api/documents/text）与查看资料片段详情（GET /api/documents/{id}）。")

    c.h("2.1.2 智能问答模块（RAG）")
    c.p("提问先在 qa.py 中调用 retrieval.search 检索：把问题切成中文二元词并去掉虚词后，在 FTS5 中按 bm25 相关度取前 5 个片段"
        "（FTS5 无命中时退回 LIKE 模糊匹配）。配置大模型时先执行一次低温度的查询改写（rewrite_query），把口语化问题改写成更适合检索的关键词，"
        "再用“原问题 + 改写词”共同检索，返回给前端的 rewritten_query 会在消息中标注“检索改写”。然后按“【1】片段内容”的格式拼接上下文，与系统提示词一起发给大模型："
        "只依据给定片段回答，引用时标注 [编号]，片段中没有相关内容时直接回答“资料中没有相关内容”。模型回答与引用片段写入 qa_messages，返回给前端的 "
        "mode 字段区分 llm 与 retrieval 两种模式；引用携带 document_id 与 seq，前端“查看原文”据此跳转到资料库并高亮对应片段。"
        "未配置 API Key 或调用失败（含超时）时，直接返回按编号列出的资料原文摘录，提示用户配置密钥后可获得更自然的回答。")

    c.h("2.1.3 在线自测模块")
    c.p("生成试卷时，quiz.py 先从整份资料中均匀抽取约 5000 字的上下文，连同 JSON 格式说明的提示词一起发给大模型，要求输出含 choice"
        "（单选，4 个选项，答案为字母）与 short（简答，含参考答案与解析）两种题型的 JSON 数组。配置大模型时对其输出做宽松解析；"
        "未配置时使用模板出题：用正则从资料中找出“×× 是指 / 指的是 / 是 / 定义为……”等定义句（允许术语与判断词之间有空格），"
        "当定义句不少于 4 条且题量不少于 2 时，前半部分题目生成 4 选 1 选择题——正确选项为该术语的定义内容，干扰项取其他术语的定义，"
        "并用“资料编号+术语”作固定随机种子保证两次生成选项一致；其余题目把定义内容挖空生成简答题。"
        "生成后的题目保存在 quizzes 与 questions 表中，列表接口支持 with_answer 参数，默认不下发答案。"
        "此外，generate_wrong_quiz 支持从错题本组卷：按最近答错时间取出未解决错题（可按知识点筛选），生成 source='wrong' 的错题重练卷。")

    c.h("2.1.4 判分与错题本模块")
    c.p("提交作答调用 grade_attempt：选择题按选项字母比对自动判分；简答题对照参考答案，由用户点击“我答对了 / 我答错了”自评，"
        "若未给出自评则用归一化后的包含匹配兜底。每次作答写入 attempts 表（题号、用户答案、是否正确、时间）。"
        "错题复习采用“连续答对 2 次才移出 + 1/3/7 天间隔”策略：wrong_questions 记录 wrong_count、streak_ok（当前连对次数）、resolved、review_stage 与 next_review_at。"
        "答对时连对次数加 1：达到 2 次置 resolved=1 并返回 resolved_from_wrong；仅 1 次时保留在错题本，把下次复习时间排到 1 天后并提示“已连对 1/2 次”；"
        "答错时连对清零、立即回到待复习，并按 1→3→7 天逐步拉长下一次复习间隔。错题重练卷复制题目时用 questions.origin_id 指向原错题，判分时回写原错题的连对与移出状态，"
        "保证在错题本内重做或在“错题重练”卷中作答都能正确推进复习进度。")

    c.h("2.1.5 学习报告模块")
    c.p("stats 接口在原有 documents、chunks、attempts、accuracy、quizzes、wrong 统计基础上，新增 trend（近 7 天每天的答题数与答对数）"
        "与 wrong_tags（未解决错题按知识点标签分组计数）、due_wrong（今日到期错题数）与 by_doc（按资料统计答题次数、答对次数与正确率）。"
        "前端 Stats.jsx 不依赖任何图表库，用纯 SVG 绘制海洋蓝配色的正确率环形图（circle 的 stroke-dasharray）、近 7 天答题趋势分段柱状图"
        "（蓝色答对、红色答错，柱顶标数字）、错题知识点与按资料横向条形图（按占比分配条目宽度）。"
        "后端 export.py 的 study_report_pdf 用 fpdf2 生成 PDF 学习报告，包含学习概览、按资料学习情况表、近 7 天趋势、错题知识点分布与待复习错题复习计划五部分。")

    c.h("2.1.6 复习提纲导出模块")
    c.p("新增 backend/export.py：先按 seq 顺序读出一个资料的全部片段，并在相邻片段之间按最多 80 字的重叠做回退，还原出完整正文；"
        "再用正则提取章节标题（Markdown 的 # 标题和“一、二、三”式章节）和核心概念定义（“×× 是指……”句式，去重后按出现顺序保留）；"
        "同时查出该资料相关的未解决错题。整理好的提纲既能输出为 Markdown 文本，也能用 python-docx 生成带标题、加粗词条和错题列表的 Word 文档"
        "（中文字体统一设为微软雅黑）。接口 GET /api/export/{doc_id}?format=md|docx 通过 RFC 5987 的 filename*=UTF-8'' 方式设置中文文件名，"
        "格式不合法返回 400，资料不存在返回 404。此外复习提纲还新增了 PDF 学习报告导出（GET /api/report/pdf，中文字体使用黑体 simhei）。")

    c.h("2.1.7 大肥鱼（鲸鱼娘）Live2D 虚拟形象模块")
    c.p("虚拟形象采用开源社区大肥鱼（鲸鱼娘）Live2D 模型（Cubism 4，含 .moc3、贴图、physics3、cdi3 与动作文件），"
        "由 frontend/public/live2d/vendor 中的 Live2D Cubism Core、PIXI.js 6.5.10 与 pixi-live2d-display 0.4.0 驱动。"
        "由于同一页面创建两个 PIXI WebGL 上下文时首个画布会出现 GL_INVALID_OPERATION 而空白，项目编写了单例渲染器 live2d.js："
        "全局只创建一个 PIXI Application 与一个 Live2DModel，按槽位优先级（首页立绘 2 > 右下角悬浮 1）把同一张画布挂载到当前槽位的容器，"
        "切换页面时迁移画布并重新计算缩放居中。模型本身没有内置表情清单，因此在 beforeModelUpdate 回调中每帧用 core.addParameterValueById "
        "叠加目标表情权重（问号、开心兴奋、星星眼、流汗，按 0.16 缓动过渡），配合答对时播放喷水动作与气泡文案，"
        "实现 idle / thinking / happy / encourage / oops 五种心情与自动回到待机。后来进一步加入口型同步：当气泡出现或处于思考状态时，"
        "根据时间函数生成开合曲线并平滑写入 ParamMouthOpenY 参数；待机时每 24 秒左右随机播放一次吐泡泡动作。"
        "若 Live2D 加载失败，Fish 组件自动改为显示静态鲸鱼娘立绘 mascot-fallback.png；用户可在设置中关闭吉祥物（状态保存在 localStorage）。"
        "点击鲸鱼娘（首页立绘或右下角悬浮形象）时会播放与开源桌宠 DSHpet（PC2005-cloud/dsh-pet，MIT）同款的点击音效 click-duck.wav："
        "使用单例 Audio、音量 0.5、100ms 内连续点击只响一次、播放失败静默忽略；设置页新增“点击音效”开关，状态保存在 localStorage，重新打开时会先试听一声。"
        "应用更名为“鲸音学园”，界面整体改为二次元学园风：粉、蓝、紫的糖果色调与高对比彩色描边，标题使用圆体与粉紫蓝渐变字，卡片、按钮与标签加入圆角、贴纸星标和柔和光晕，页面图标与 exe 图标也换成鲸鱼娘头像；"
        "背景升级为动态梦幻天空：粉彩渐变天空中漂浮着云朵，彩虹缓缓旋转、星星闪烁、偶有流星划过、樱花瓣随风飘落，"
        "并叠加与鲸鱼娘大肥鱼呼应的深海风：海水由浅入深渐变，海底光束斜射，小鱼游动、水母漂浮、气泡上升，海床上有摇曳的海草、珊瑚与海星；"
        "首页原“AI 智能体综合应用设计”装饰徽标已去掉；"
        "新增开机与结束动画：启动时仿游戏开场在深海底色上展示大 Logo（鲸鱼娘徽章、圆环星点、大字标与进度光条，约 2.5 秒后淡出），"
        "关闭原生窗口时由桌面启动器拦截并播放告别画面（鲸鱼娘、字标与“下课啦”提示，约 1.6 秒后再真正退出）；"
        "这些装饰位于内容下方的独立层并遵循系统“减少动态效果”设置，不遮挡阅读与操作；"
        "顶部导航进一步改为悬浮的“液态玻璃”胶囊栏——半透明毛玻璃背景（backdrop-filter 模糊与饱和度增强）、"
        "虹彩渐变描边、内阴影高光以及循环扫过的流动光泽，页面滚动时下方内容透过玻璃被实时模糊。"
        "在此基础上参考开源项目青音液态玻璃（Qyin Liquid Glass 2.0，MIT 许可）的控件实现，把其 CSS 玻璃内核与弹簧手感接入顶部导航、"
        "大模型配置弹窗的云端/本地页签和设置页的吉祥物开关：选中胶囊由独立的玻璃层绘制，随页面切换滑动，按住可拖动换页、松手后回弹折返，"
        "支持方向键与 Home/End 切换，并遵循系统“减少动态效果”设置；原生的按钮、页签与复选框语义保持不变。"
        "在控件级玻璃之上，又做了一轮全局液态玻璃与整体 UI 优化：定义统一的玻璃材质变量（渐变半透明填充、模糊与饱和度、白色高光边与内外阴影），"
        "覆盖全站卡片（首页 Hero、统计卡、功能卡、资料卡、自测与错题卡、图表卡、设置卡）、主/次按钮、输入框与下拉框、问答气泡与输入栏、提交条、"
        "弹窗面板以及标签和气泡等小组件，并加强页面底层的海洋光斑，让玻璃有可折射的颜色；同时加宽主内容区、统一悬停/按压/聚焦反馈、"
        "修正错题专项卡片的空白间距。图 3-1 至图 3-12 的界面截图均为该版效果。")

    c.h("2.1.8 设置与降级策略")
    c.p("设置保存在 settings 表中（Base URL 默认 https://api.deepseek.com/v1，模型默认 deepseek-chat），对外接口 public_settings 只返回是否已配置密钥"
        "（has_key），不会回传明文 Key；“测试连接”接口发送一条极短的对话请求验证配置是否可用。所有依赖大模型的功能都先判断 is_configured："
        "未配置时自动走本地降级路径，保证零配置也能完整演示所有页面。前端在首次进入且未配置 Key 时优先弹出 KeyModal 引导弹窗，"
        "提供 DeepSeek 开放平台链接、“暂不配置，先跳过”与“保存并启用”三种操作，选择结果记录在 sessionStorage，同一会话不再重复弹出。"
        "设置页还提供数据管理：导出数据库备份（使用 sqlite3 backup API 生成一致性副本）与清空全部学习数据（按外键顺序删除资料、片段、索引、会话、题目、作答与错题并重置自增序列，保留大模型设置）。")

    c.h("2.1.9 本地大模型部署助手")
    c.p("考虑到在线 API Key 需要注册与付费、且部分场景不适合联网，系统同时支持在本机部署免费离线的大模型。新增 backend/hardware.py："
        "通过 Windows API（GetSystemMetrics / GlobalMemoryStatusEx）与 wmic/PowerShell 查询 CPU 型号、内存容量、显卡型号与显存、系统盘可用空间，"
        "并探测本机 11434 端口（Ollama）与 1234 端口（LM Studio）是否在运行、拉取已下载模型列表。内置 8 个候选模型（Qwen2.5 0.5B~14B、DeepSeek-R1 1.5B/7B、Llama3.2 3B 等），"
        "根据“显存优先、内存兜底”的规则给出每款模型的适配结论（★ 最适合 / 流畅 / 勉强 / 不推荐）与推荐理由，并生成可直接复制的 ollama pull 命令。"
        "前端新增 LocalModelPanel 组件，同时嵌入首次启动的大模型配置弹窗（“云端 API Key / 本地大模型”两个页签）与设置页；"
        "点“使用此模型”会自动把接口地址填为 http://127.0.0.1:11434/v1、模型名填为所选模型、API Key 留空。后端 llm.py 对本地地址（127.0.0.1/localhost）不要求 API Key，"
        "同时识别 OpenAI 兼容的 Ollama / LM Studio 服务，使问答、查询改写与自动出题无需任何云端密钥也能获得大模型能力。")

    c.h("2.1.10 流式问答、混合检索与学习能力增强（v1.2）")
    c.p("在功能完整可用的基础上继续参考开源项目做了一轮增强：①问答接口新增 SSE 流式输出（POST /api/qa/stream 逐段返回 meta / delta / done 事件），"
        "前端逐字显示并支持“停止生成”与“重新回答”，中断时也会保存已生成的部分回答；②检索由纯 FTS5 升级为 BM25 与哈希向量余弦的混合打分（0.62×BM25 + 0.38×向量相似度），"
        "返回结果同时携带两种分数，前端在出处处标注“混合检索”；③正文中的 [编号] 渲染为可点击引用，点击即可打开资料库对应片段并高亮；"
        "④资料库新增 Excel(.xlsx) 解析、网页链接导入与片段目录，图片与扫描版 PDF 预留可选 OCR 适配（rapidocr_onnxruntime + pymupdf，未安装时明确提示）；"
        "⑤模板出题新增 Cloze 填空并自动判分；新增“闪卡背诵”页，从定义句提取术语—释义卡，可翻面、打乱并导出 Anki CSV；"
        "⑥学习报告新增每日目标、近 12 周学习日历热力图与知识点掌握雷达图；⑦设置页新增深色模式（深海夜潜主题），偏好持久化在浏览器本地，首次进入首页即可生效；"
        "⑧新增 GitHub Actions CI 工作流自动运行前后端测试与前端构建。新增后端测试 tests/test_optimizations.py（8 个用例），后端测试总数 38 个、前端 20 个，全部通过。")

    c.h("2.1.11 原生桌面窗口模块")
    c.p("desktop.py 是桌面版启动器：先在独立线程中启动内嵌的 Uvicorn 服务（8000 端口被占用时自动改用空闲端口，log_config=None 以避开打包后日志配置失效），"
        "轮询 /api/health 就绪后调用 pywebview.create_window 创建标题为“鲸音学园 · AI 课程学习助手”的原生窗口，并开启 ALLOW_DOWNLOADS 以支持导出下载；"
        "若缺少 WebView2 运行时或 pywebview 则自动退回系统默认浏览器打开。启动时调用 SetProcessDpiAwareness 开启 Per-Monitor DPI 感知，"
        "按逻辑分辨率计算窗口宽高与居中坐标（上限 1280×880，下限 900×600），再通过 win.move 校正位置，避免 150% 缩放下页面被放大裁剪或窗口超出屏幕。"
        "数据库默认放在程序旁的 data/zhixue.db，目录不可写时退回 %LOCALAPPDATA%\\ZhixueXiaozhu。")

    c = Cursor(doc, find_para(doc, "2.2 核心部分说明"))
    c.h("（一）数据库设计")
    c.p("数据库共 10 张表（9 张常规表 + 1 张 FTS5 虚表），结构如表 2-2 所示。")
    c.table(
        ["表名", "作用", "关键字段"],
        [
            ["documents", "资料信息", "id、title、course、filetype、size、chunk_count、hash、raw_text、created_at"],
            ["chunks", "资料片段", "id、document_id、seq、text"],
            ["chunks_fts", "全文检索虚表（FTS5）", "rowid（对应 chunks.id）、tokens"],
            ["qa_sessions", "问答会话", "id、title、created_at"],
            ["qa_messages", "问答消息", "id、session_id、role、content、citations_json、mode、created_at"],
            ["quizzes", "自测卷", "id、document_id、title、source、created_at"],
            ["questions", "题目", "id、quiz_id、type、stem、options_json、answer、explanation、knowledge_tag、origin_id"],
            ["attempts", "作答记录", "id、question_id、user_answer、is_correct、created_at"],
            ["wrong_questions", "错题本", "question_id、wrong_count、resolved、streak_ok、review_stage、next_review_at、last_wrong_at"],
            ["settings", "系统设置", "key、value"],
        ],
        widths=[2.8, 3.4, 8.8],
        caption="表 2-2 数据库表结构说明",
    )

    c.h("（二）中文全文检索")
    c.p("SQLite FTS5 默认的 unicode61 分词器按空格切分，无法直接对中文分词。为了让项目不额外依赖分词库，retrieval.py 自行实现二元切分："
        "把连续的汉字切成相邻的两字词项（如“数据库系统”切成“数据 / 据库 / 库系 / 系统”），英文和数字按单词切分并转小写；"
        "再过滤掉“的是、什么、怎么”等由虚词组成的二元词。查询与入库使用同一套 tokenize，因此“数据库系统是什么意思”也能命中资料中的“数据库系统”片段。"
        "检索使用 FTS5 的 bm25 函数排序，返回片段内容及所属资料标题，供问答拼接上下文和前端显示出处。")

    c.h("（三）检索增强生成的约束与降级")
    c.p("问答的提示词中明确三条要求：只根据给定资料片段作答；每个结论后用 [编号] 标注来源片段；片段中没有相关内容时直接回答“资料中没有相关内容”。"
        "这样既减少了模型“一本正经胡说八道”的情况，也让用户能核对答案的出处。考虑到演示环境可能没有 API Key，系统为所有生成式功能设计了降级路径，"
        "如表 2-3 所示。")
    c.table(
        ["功能", "配置大模型时", "未配置大模型（降级）"],
        [
            ["智能问答", "依据检索片段生成答案并标注 [编号] 出处", "返回带编号出处的资料原文摘录"],
            ["在线自测", "大模型输出 JSON 题目（单选 + 简答 + 解析）", "模板出题：从资料定义句生成 4 选 1 选择题 + 简答题"],
            ["测试连接", "发送最小对话请求验证配置", "提示先填写 API Key"],
        ],
        widths=[2.4, 6.6, 6.0],
        caption="表 2-3 生成式功能的双模式设计",
    )

    c.h("（四）切块重叠还原与提纲生成")
    c.p("切块时保留 80 字重叠是为了让跨越边界的句子在两个片段中都有上下文，但在导出提纲时需要还原成完整原文。"
        "reconstruct_text 顺序拼接相邻片段：对每个新片段，逐步增大 k（不超过 80），若前文末尾 k 个字与新片段开头 k 个字相同，则只追加新片段第 k 个字之后的部分。"
        "还原后的文本再用两条正则提取提纲要素：HEADING_RE 匹配行首的“# 标题”或“一、标题”等章节行；DEF_RE 匹配“×× 是指 / 指的是 / 是指……是 / 定义为 / 称为”等定义句。"
        "Word 导出使用 python-docx，为每个 run 单独设置中文字体（w:eastAsia = 微软雅黑）。")

    c.h("（五）大模型输出解析与双轨判分")
    c.p("大模型的输出并不总是“标准 JSON”：可能带 ```json 代码块围栏、前后附带说明文字，或题量不符合要求。parse_questions_json 先去掉代码块围栏，"
        "再截取最外层 [ ] 或 { } 片段做 json.loads；normalize_question 逐题校验——选择题必须有 4 个选项且答案在 A–D 之内，简答题必须有题干和参考答案，"
        "不合格的题目直接丢弃，不足题量时可用模板题补齐。判分环节，选择题由后端自动比对选项字母；简答题的表述多样，纯字符串比较误判率高，"
        "因此以“对照参考答案自评”为主、归一化包含匹配为辅，并把每次作答与错题状态变化落库，供学习报告和错题本使用。")

    c.h("（六）大肥鱼 Live2D 形象的状态联动与单例渲染")
    c.p("虚拟形象不依赖网络：模型、贴图与运行时库全部随前端静态资源本地分发，离线也可渲染。App.jsx 维护统一的 notify 机制："
        "问答提交时切换为 thinking（问号表情 + “让我想想…”），答对或导出成功时切换 happy（开心表情 + 喷水动作），答错时切换 encourage（星星眼打气），"
        "接口失败时切换 oops（流汗），并在给定毫秒数后自动恢复 idle；点击鲸鱼娘会随机换一句鼓励的话。"
        "为防止多 WebGL 上下文冲突，live2d.js 以订阅者模式管理槽位：任何时刻只有优先级最高的槽位持有画布，其余槽位显示占位，页面切换时自动迁移。"
        "口型参数 ParamMouthOpenY 与表情参数在同一每帧回调中写入，思考或气泡出现时开合幅度增大，空闲时只保留轻微呼吸感；"
        "模型加载失败时退回静态立绘。"
        "模型来源与许可（B 站 @氵六青 的模型，经 Andersen216/dsh-whale-girl-live2d 采用，美术素材 CC BY-NC-SA 4.0 非商业使用）已在首页、"
        "设置页与 third_party 目录中署名存档。玻璃控件使用 Qyin24/qyin-liquid-glass 2.0 的 MIT 许可源码（版权声明与许可全文见 third_party/qyin-liquid-glass/）。"
        "点击音效 click-duck.wav 取自 PC2005-cloud/dsh-pet（MIT），许可与来源说明见 third_party/dsh-pet-click-sound/。")

    c.h("（七）错题间隔复习与专项组卷")
    c.p("错题本的目标不是简单记错题，而是安排复习节奏。系统定义 REVIEW_INTERVALS = (1, 3, 7)（单位天）：答对的题连续答对次数加 1，达到 2 次才移出错题本，"
        "仅答对 1 次时将下次复习时间设为 1 天后；再次答错时连对清零、立即待复习，并按已进入错题本的复习阶段把下次间隔拉长为 3 天、7 天。"
        "每一次复习时间只作为计划提示，用户仍可随时在错题本中主动重做或开始错题专项练习。错题重练卷复制题目会带来一个问题："
        "判分时若按副本题目 id 查询错题本，就找不到原错题，导致连对次数与移出状态不更新；因此在 questions 表新增 origin_id 字段记录原错题题目编号，"
        "判分时统一用 origin_id 回写原错题的连对次数、下次复习时间与移出状态，并新增 API 测试覆盖“错题重练答对两次后移出”的完整流程。")

    c.h("（八）数据备份与清空")
    c.p("所有资料、索引、题库、作答记录与错题都保存在本地 SQLite 文件 data/zhixue.db。设置页的“导出数据库备份”调用 GET /api/backup，"
        "后端使用 sqlite3.Connection.backup 把当前数据库复制到临时文件后下载，保证在 WAL 模式下也得到一致性副本；"
        "“清空全部学习数据”调用 POST /api/data/clear，按外键依赖顺序清空 attempts、wrong_questions、questions、quizzes、qa_messages、qa_sessions、"
        "chunks_fts、chunks、documents 并重置 sqlite_sequence，但保留 settings 表中的大模型配置，清空后自动刷新页面统计。")

    # ---------- 3 运行结果展示 ----------
    c = Cursor(doc, find_para(doc, "3.1 主要功能展示与说明"))
    c.p("运行环境：Windows 11（150% 显示缩放）、Python 3.12、Node.js 24、Microsoft Edge WebView2 运行时。启动方式有三种：一是双击项目根目录下的"
        "“启动鲸音学园.bat”，脚本会自动检测并在缺失时创建 .venv 虚拟环境、安装 requirements.txt 依赖、构建前端，然后以 pythonw 启动 desktop.py 打开原生应用窗口；"
        "二是直接运行 PyInstaller 打包的“鲸音学园.exe”（无需 Python / Node）；三是开发时手动启动 uvicorn 后端并用浏览器访问 http://127.0.0.1:8000。")
    c.p("在原生窗口中走通的主要流程如下：①首次进入时优先弹出 API Key 配置引导弹窗，可填写 Key 或点击“暂不配置，先跳过”，弹窗内提供 DeepSeek 开放平台链接；"
        "②首页显示二次元学园风界面与 Live2D 鲸鱼娘立绘（会眨眼、呼吸并跟随鼠标，说话时口型张合），点击鲸鱼娘切换开心表情与气泡提示；"
        "③进入“资料库”可加载示例资料、批量上传文件或粘贴文本导入（如“计算机网络-期末速记”），并查看切块数量与片段内容、重建索引或删除；"
        "④在“智能问答”提问得到带 [1] 等出处编号的回答（未配置密钥时为原文摘录），点击引用旁的“查看原文”直接跳到资料库对应片段并高亮；"
        "⑤在“在线自测”生成 5 道题：修复定义句正则后，模板出题实际生成 2 道 4 选 1 选择题和 3 道简答题，提交选择题后立即判分，答错的题自动进入错题本；"
        "⑥在“错题本”可以看到题目来源资料、知识点、已连对次数与下次复习日期，点击“只练错题（2 题）”生成《错题重练（2 题）》专项卷，"
        "连对 1 次时提示“已连对 1/2 次，再答对一次移出错题本”，连续答对 2 次后移出；"
        "⑦打开“学习报告”查看蓝色配色的正确率环形图、近 7 天趋势、按资料学习情况与错题知识点分布，并点击“导出 PDF 学习报告”得到约 27KB 的 PDF 文件，"
        "也可选择资料导出 Markdown / Word 复习提纲；⑧在“设置”中关闭吉祥物开关后悬浮鲸鱼娘立即隐藏，重新打开恢复；关闭“点击音效”后点击鲸鱼娘只换气泡文案、不再出声；"
        "导出数据库备份得到 SQLite 文件，清空学习数据后统计归零。")
    c.p("自动化测试：后端编写了 38 个 pytest 用例，覆盖中文分词与滑窗切块、DOCX/PPTX/XLSX 解析、网页链接导入、同名去重与重建索引、混合检索、查询改写与大模型超时降级、本地模型免 Key 调用与硬件推荐规则、"
        "大模型 JSON 解析、模板出题（含 4 选 1 选择题与干扰项稳定性）、错题专项组卷、判分与错题连对 2 次移出、1/3/7 天间隔复习、学习报告统计与按资料统计、"
        "提纲导出（Markdown 与 docx）、PDF 学习报告、数据库备份与清空，以及完整的 API 主流程；前端编写了 20 个 Vitest + Testing Library 用例，"
        "覆盖首次大模型引导弹窗、本地大模型助手（硬件展示、推荐模型、一键使用、已运行服务发现）、首页待复习提醒与吉祥物开关、点击音效（默认开启、音量 0.5、100ms 节流、关闭静音、播放失败静默）、api 错误处理，全部通过。实测导出的人工智能导论提纲包含 5 个章节标题和 20 条核心概念定义，"
        "Word 文档可正常打开并编辑，PDF 学习报告约 27KB 且以 %PDF- 开头。")
    c.p("需要说明的是：由于开发环境没有提供真实的大模型 API Key，“在线问答”和“自动出题”在真实大模型下的效果尚未进行端到端验证，"
        "仅通过单元测试验证了提示词构造与 JSON 输出解析逻辑；在“设置”页填入任意 OpenAI 兼容接口的密钥后，点击“测试连接”即可确认是否可用。"
        "桌面窗口方面，已在源码运行方式与打包后的 exe 上分别实测：窗口标题栏、最小化 / 最大化 / 关闭按钮正常，界面在 1920×1320 物理像素窗口内完整显示不被裁剪，"
        "Live2D 模型在首页立绘与页面内右下角悬浮两种形态下均正常渲染。")

    c = Cursor(doc, find_para(doc, "3.2 系统运行结果展示"))
    c.img(SHOTS / "e2e-keymodal.png", "图 3-1 首次进入时的大模型配置引导弹窗（云端 API Key / 本地大模型两个页签，含 DeepSeek 开放平台链接与跳过按钮）")
    c.img(SHOTS / "e2e-home.png", "图 3-2 学习台首页：二次元学园风 × 深海风与动态背景、Live2D 鲸鱼娘大肥鱼与 5 张功能卡")
    c.img(SHOTS / "e2e-docs.png", "图 3-3 资料库：批量上传、粘贴文本导入、查看片段与重建索引")
    c.img(SHOTS / "e2e-citation-jump.png", "图 3-4 问答引用“查看原文”跳转到资料库并高亮对应片段")
    c.img(SHOTS / "e2e-quiz-choice.png", "图 3-5 在线自测：无 Key 模板出题生成的 4 选 1 选择题")
    c.img(SHOTS / "e2e-wrongbook.png", "图 3-6 错题本：知识点、连对次数与下次复习日期")
    c.img(SHOTS / "e2e-wrong-quiz.png", "图 3-7 错题重练：从错题本抽取题目组成的专项练习卷")
    c.img(SHOTS / "e2e-stats.png", "图 3-8 学习报告：每日目标、学园风配色图表、学习日历热力图、知识点掌握雷达与 PDF 导出")
    c.img(SHOTS / "e2e-settings.png", "图 3-9 设置：大模型配置、吉祥物与点击音效开关、数据备份 / 清空")
    c.img(SHOTS / "desktop-window.png", "图 3-10 打包后的原生桌面窗口（鲸音学园.exe）运行效果")
    c.img(SHOTS / "e2e-boot.png", "图 3-11 开机动画：深海底色上的大 Logo、鲸鱼娘徽章与进度光条")
    c.img(SHOTS / "e2e-ending.png", "图 3-12 结束动画：关闭窗口前的告别画面（鲸鱼娘、字标与“下课啦”）")
    c.img(SHOTS / "e2e-cards.png", "图 3-13 闪卡背诵：自动生成的术语卡、翻面与 Anki CSV 导出")
    c.img(SHOTS / "e2e-dark.png", "图 3-14 深色模式（深海夜潜主题）下的学习台首页")

    # ---------- 4 问题与解决方案 ----------
    ph4 = find_para(doc, "记录实施过程中遇到的问题、原因分析及解决方法。")
    replace_text(ph4, "项目实施过程中遇到的主要问题、原因分析及解决方法如表 4-1 所示。")
    c = Cursor(doc, ph4)
    c.table(
        ["序号", "问题", "原因分析", "解决方法"],
        [
            ["1", "后端依赖未预装", "开发机只有 Python 3.12 与 Node 24 基础环境，FastAPI、uvicorn、pytest、pypdf、python-docx 均未安装",
             "在项目内创建独立 .venv 虚拟环境，用 requirements.txt 安装依赖；启动脚本自动检测并安装，隔离系统环境"],
            ["2", "SQLite FTS5 无法直接检索中文", "默认 unicode61 分词器按空格切分，整句中文被当作一个词",
             "入库前把文本切成“字二元 bigram + 英文单词”的 tokens 存入 chunks_fts，查询用同样方式分词并用 bm25 排序；无命中时退回 LIKE 模糊匹配"],
            ["3", "删除资料时报错 cannot DELETE from contentless fts5 table: chunks_fts", "最初把 chunks_fts 建成了 content='' 的 contentless 虚表，该类型不支持按 rowid 删除",
             "改为普通 FTS5 虚表保存 tokens 列，删除时按 rowid 同步删除索引行，并重建数据库"],
            ["4", "没有大模型 API Key 时问答与出题不可用", "演示环境无法保证有可用密钥",
             "设计降级策略：问答退回“检索摘录”模式，出题退回“定义句模板出题”模式，全部功能离线可演示"],
            ["5", "简答题难以自动判分", "自然语言答案表述多样，纯字符串比较误判率高",
             "选择题按选项字母自动判分；简答题对照参考答案后由用户自评，仍保留归一化包含匹配兜底；答案默认不随试卷下发"],
            ["6", "大模型输出的 JSON 常带代码块围栏或说明文字", "生成式模型输出格式不稳定",
             "编写宽松解析器：去除 ```json 围栏、截取最外层括号片段，逐题校验（选择题须 4 个选项且答案合法），不合格题目丢弃"],
            ["7", "定义句被切块截断、提纲结构难提取", "按 500 字切块时定义句可能跨越片段边界",
             "导出前按 seq 拼接片段，并按 80 字重叠做回退还原完整文本；用正则识别 Markdown 标题和“一、二、三”章节标题"],
            ["8", "中文文件名下载乱码、前端字段与接口不一致", "HTTP 头默认 Latin-1 编码；前端按 filename 取字段，接口实际返回 filetype、size、chunk_count",
             "使用 RFC 5987 的 filename*=UTF-8'' 形式编码中文文件名；对照接口真实返回修正文档卡片显示字段"],
            ["9", "页面同时放置两个鲸鱼娘时首个 WebGL 画布空白，gl.getError() 返回 1282 (GL_INVALID_OPERATION)",
             "首页立绘与右下角悬浮各自创建 PIXI Application 并重复加载同一 Live2D 模型，多 WebGL 上下文相互冲突",
             "新增 live2d.js 单例渲染器：全局只保留一个 PIXI 应用与一个模型，按槽位优先级挂载同一张画布，页面切换时迁移画布并重算缩放居中"],
            ["10", "自绘的 Q 版鲸鱼娘与用户期望的形象差距大", "自己用 SVG 拼绘的卡通鱼不能满足对“大肥鱼（鲸鱼娘）”真实形象的期待",
             "检索 B 站与 GitHub 后采用开源社区现成的 Live2D 模型（Andersen216/dsh-whale-girl-live2d），保留原作者署名并按 CC BY-NC-SA 4.0 非商业使用"],
            ["11", "原生窗口中页面被明显放大、右侧内容被裁剪", "系统显示缩放为 150% 时 pywebview 窗口未开启 DPI 感知，窗口是 1280 物理像素而 WebView2 按 1.5 倍渲染",
             "启动时调用 SetProcessDpiAwareness 开启 DPI 感知；按逻辑分辨率计算窗口尺寸与居中坐标（上限 1280×880），不再手工乘缩放系数，并通过 win.move 校正位置"],
            ["12", "打包后的 exe 启动即弹窗“Unhandled exception in script: Unable to configure formatter 'default'”",
             "windowed 模式看不到控制台；读取弹窗文本定位到 uvicorn 默认日志配置在冻结环境中无法解析格式化器",
             "Uvicorn Config 传入 log_config=None 跳过其 dictConfig，改用系统默认日志；补充 --collect-submodules backend 与 --collect-all webview 后重新打包并验证"],
            ["13", "未配置大模型时模板出题只能生成简答题，题型单一", "模板出题最初只用定义句挖空成简答题，没有配置 Key 的用户体验不到选择题",
             "定义句不少于 4 条时，取其他术语的定义作干扰项生成 4 选 1 选择题，并以“资料编号+术语”作固定随机种子保证选项稳定；同时把定义句正则改为允许术语与判断词之间有空白，修复“TCP 是指……”被漏检的问题"],
            ["14", "错题重练卷答对后，原错题不更新连对次数也不移出错题本", "错题组卷会复制题目生成新题号，判分时按副本题号查询错题本找不到原记录",
             "questions 表新增 origin_id 指向原错题，判分与连对/间隔复习统一回写 origin_id 对应的错题；新增 API 测试覆盖错题重练连对 2 次后移出"],
            ["15", "导出 PDF 学习报告时报错 Not enough horizontal space to render a single character", "fpdf2 的 multi_cell 默认 new_x 保持在右侧，多次调用后光标停在页边导致无法再渲染字符",
             "标题等 multi_cell 调用显式指定 new_x='LMARGIN'、new_y='NEXT'，让光标回到左边距下一行；新增 PDF 测试断言文件头 %PDF- 与文件大小"],
            ["16", "编写前端测试时 npm/vite 报错 Unexpected token '﻿', package.json is not valid JSON", "PowerShell 5.1 的 Set-Content -Encoding UTF8 默认写入 BOM，Vite/PostCSS 解析 package.json 时不接受 BOM",
             "改用 .NET UTF8Encoding($false) 的 WriteAllText 重写无 BOM 文件，并清理所有测试配置文件的 BOM 后重新运行通过 11 个前端用例"],
            ["17", "吉祥物开关与统计卡片在页面中排版不整齐", "设置表单的 label 规则让复选框变成纵向居中，6 张统计卡在 5 列网格中落单，功能卡也出现 4+1 换行",
             "为 label.toggle 提高选择器优先级改为横向对齐，统计网格与功能网格改用 repeat(auto-fit, minmax(...)) 自适应列数，最终在 1280 宽度下功能卡一行 5 张"],
        ],
        widths=[1.0, 3.4, 5.0, 5.6],
        caption="表 4-1 问题、原因分析与解决方法",
        size=10,
    )
    c.p("上述问题中，最有代表性的是第 2、3 条关于 SQLite 全文检索的问题。第一次写测试时，删除资料的用例全部失败，报错正是 contentless 虚表不允许 DELETE；"
        "查阅 SQLite 文档后把虚表改为普通 FTS5 表并保存预分词的 tokens 列，既解决了删除问题，也保留了不需要外部分词库的轻量方案。"
        "第 4、5 条体现了“演示可用性优先”的思路：与其依赖不一定随时可用的外部 API，不如为每个 AI 功能准备确定性的降级路径和判分方式。"
        "第 9～12 条是后期加入真实鲸鱼娘形象与原生窗口时遇到的新问题：从多 WebGL 上下文冲突、到高 DPI 下的界面裁剪、再到打包后日志配置失效，"
        "通过先用最小探针（读取 gl.getError、打印 innerWidth/devicePixelRatio、读取弹窗文本）定位根因再动手修改，避免了盲目试错。"
        "第 13～17 条来自第二轮功能优化与体验打磨：包括模板选择题、错题重练的回写 bug、fpdf2 光标位置问题、PowerShell 写文件带 BOM 的坑以及响应式排版问题，"
        "说明一个项目从“能运行”到“好用”还需要大量这样的小迭代，而自动化测试和实际截图验证是保证迭代不引入回归的关键。")

    # ---------- 5 总结与心得体会 ----------
    ph5 = find_para(doc, "总结本次课程设计的收获、存在的不足及后续改进方向。")
    replace_text(ph5, "这次课设做的是一个从资料上传、检索问答、自动出题、错题整理到学习报告导出的完整学习闭环。最大的收获是把课上分散的大模型、提示词、RAG、结构化输出、前后端和数据库串成了一个能跑起来的项目，体会到 AI 应用不只是调个接口，数据、检索、提示词、解析和界面每一环都会影响最终效果。")
    c = Cursor(doc, ph5)
    c.p("技术上让我印象最深的是，RAG 答得好不好，首先看检索质量，提示词反而在其次。开发中也遇到不少现实问题：中文分词不好处理、FTS5 虚表有限制、"
        "模型输出的 JSON 不稳定、演示环境没有 API Key，所以我给每个功能都准备了降级方案。后端 38 个、前端 20 个测试也很有帮助，"
        "每次改完跑一遍就能知道有没有影响别处，才敢放心继续改。")
    c.p("系统还有不少不足：目前是单机单用户，没有登录；大模型调用不是流式，等待偏长；扫描版 PDF 不支持 OCR；模板出题依赖“×× 是指”句式，"
        "选择题干扰项难度偏低；由于没有真实 API Key，在线问答和出题的真实效果还没法完整验证；虚拟形象是社区二创模型，"
        "原生窗口也只在我这台 150% 缩放的 Win11 上测过。后续我想试试混合检索、流式输出和多模型切换，补上 OCR，把错题导出成 Anki 卡片；"
        "形象方面希望能自己画一版原创的，或者至少加上拖动、更多动作和语音。")
    c.p("这次也让我觉得 AI 更像是“副驾驶”，不是替代者。它能很快给出方案和代码草稿，但需求怎么取舍、结果对不对、文档和数据能否对上，"
        "还是得自己跑起来、写测试、发现问题再一点点改，才能变成自己的工程能力。用开源素材时也要查清作者和协议，并在项目里如实标注。")

    # ---------- 附录 AI 工具使用记录 ----------
    last = doc.paragraphs[-1]
    c = Cursor(doc, last)
    c.h("附录 AI 工具使用记录", size=16)
    c.p("本项目在选题、开发、测试与报告整理过程中使用了生成式 AI 编程助手辅助，以下如实记录主要使用的工具、提示词、生成内容以及后续的修改优化过程。"
        "所用 AI 工具名称为 DeepSeek Harness AI 编程助手（基于 DeepSeek 大模型）。所有 AI 生成的内容均经本人核对、实际运行验证并修改后使用。")
    c.table(
        ["序号", "实施阶段", "主要提示词（摘要）", "AI 生成内容", "后续修改或优化"],
        [
            ["1", "选题与初步计划", "“根据《人工智能技术与应用课程设计报告（模版）》和截图要求，提供一份初步计划书”",
             "三个候选选题的对比表、推荐选题“鲸音学园”的详细方案、7 天进度安排与报告提纲",
             "按实际技术栈把 Vue 3 / Python 3.11 改为 React 18 / Python 3.12；按自己的新想法补充“大肥鱼虚拟形象”功能"],
            ["2", "后端开发", "“按计划书实现鲸音学园：FastAPI + SQLite FTS5 + React 前端，无 Key 时能降级演示”",
             "数据库表结构、文档解析与切块、中文二元分词与 FTS5 检索、问答与出题模块、API 路由和 13 个测试用例",
             "跑测试发现 contentless FTS5 虚表不能按 rowid 删除，改为普通虚表；人工核对接口字段并补充边界处理"],
            ["3", "前端与大肥鱼形象", "“给项目加上大肥鱼虚拟形象，按状态切换表情；大肥鱼是网上的鲸鱼娘虚拟形象，整体 UI 风格也要接近她”",
             "第一版 Fish.jsx 为纯 SVG 卡通鱼，后改为海洋蓝主题与 Live2D 鲸鱼娘组件（live2d.js 单例渲染、表情参数叠加）、全局 notify 状态机制，以及各功能页面",
             "自己先画的一版 Q 版鲸鱼娘未达预期，改为检索开源社区模型；调整悬浮层级；修掉多 WebGL 上下文导致的首个画布空白；对照接口真实返回修正文档卡片字段"],
            ["4", "联调与测试", "“启动服务并用浏览器验证上传资料、问答、出题、错题本到移出的完整流程，并保存运行截图”",
             "联调步骤、问题定位建议和 4 张运行截图（首页、问答、自测、学习报告）",
             "实际在浏览器中逐步点击验证，记录每一步结果；对截图和页面细节（如错误提示样式）提出调整"],
            ["5", "功能迭代（加分项）", "“继续开发：学习统计图表（正确率、近 7 天趋势、错题知识点分布）+ 复习提纲导出 Markdown / Word”",
             "stats 接口的 trend 与 wrong_tags 统计、export.py 提纲生成模块、导出接口、Stats.jsx 纯 SVG 图表和 3 个新测试",
             "检查导出文件内容（20 条定义、Word 可正常打开），补充异常参数测试，重新构建前端并打包"],
            ["6", "报告与文档", "“根据报告模板和项目实际实现，起草课程设计报告，并如实记录 AI 工具使用情况”",
             "报告各章节初稿、问题与解决方案表、AI 工具使用记录表以及 README 和启动脚本",
             "对照项目实际数据逐项核对（表数量、测试数量、接口和截图）；按自己的理解改写文字并补充心得体会"],
            ["7", "虚拟形象迭代", "“你去 B 站上搜一下，不是这个啊；再上 GitHub 搜一下有没有好的项目，值得借鉴的，加入该项目中”",
             "检索结果：B 站大肥鱼（鲸鱼娘）二创形象与 Live2D 模型信息；GitHub 候选项目对比与筛选结论，最终选定 Andersen216/dsh-whale-girl-live2d（MIT 代码 + CC BY-NC-SA 4.0 模型）",
             "核对 LICENSE 与作者署名链并保存到 third_party；把模型与运行时库下载到 frontend/public/live2d 本地分发；在首页与设置页补充致谢"],
            ["8", "原生桌面窗口", "“我不需要放到浏览器中，我要一个正常使用的窗口，就像正常的软件一样”",
             "desktop.py 改用 pywebview + WebView2 创建原生窗口，打包命令改用 --windowed 与 --collect-all webview",
             "实测发现高 DPI 下界面被放大裁剪，补充 DPI 感知与逻辑分辨率几何计算；通过读取弹窗文本定位并修复 uvicorn 日志配置导致的打包启动异常；重打包并截图验证"],
            ["9", "报告与文档二次更新", "“把鲸鱼娘形象、海洋蓝 UI、原生窗口与打包过程同步到报告和说明文档”",
             "更新后的报告正文、截图（Live2D 首页 / 互动 / 悬浮 / 原生窗口）、问题表新增 4 条、AI 工具记录新增 3 条，以及 README 与使用说明",
             "核对每张新截图均来自实际运行；按项目真实情况改写不足与改进方向，并注明模型许可与非商业用途"],
            ["10", "功能优化迭代（第二轮）", "“你认为还有哪些可以优化的地方？”→ 选定“2,3,4,5,6,7,8,9”全部实施（除流式大模型外）",
             "无 Key 模板选择题、错题连对 2 次与 1/3/7 间隔复习、错题专项组卷、PPTX/批量上传/粘贴导入/去重/重建索引、查询改写与引用跳转原文、"
        "PDF 学习报告与按资料统计、海洋蓝图表、口型同步与静态立绘兜底、吉祥物与点击音效开关、数据备份与清空、鲸鱼娘 exe 图标、本地大模型硬件检测与模型推荐、流式问答与混合检索、闪卡与 Anki 导出、学习日历热力图与知识点雷达、深色模式，以及后端 38 个 + 前端 20 个测试",
             "实际运行测试时发现并修复了模板正则漏检“TCP 是指”、错题重练不更新原错题（新增 origin_id）、fpdf2 多段文本溢出、PowerShell BOM 破坏 package.json、"
             "吉祥物开关与网格排版等问题，并逐页截图验证后才打包"],
            ["11", "首次启动引导", "“在进入界面的时候，优先弹出 API key 的配置，可选择配置或不配置，提供跳转链接 DeepSeek 开放平台”",
             "KeyModal 组件与 App 中的触发逻辑：未配置 Key 且本会话未跳过时自动弹出，提供 api_key 输入、DeepSeek 开放平台链接、“暂不配置，先跳过”与“保存并启用”，保存后立即生效并联动刷新健康状态",
             "把“已提醒/已跳过”状态存入 sessionStorage 避免每次刷新都弹；用 Testing Library 为跳过、空 Key 校验、保存回调编写 3 个自动化测试，并截图确认弹窗样式"],
        ],
        widths=[1.0, 1.9, 3.8, 4.2, 4.1],
        caption="表 A-1 AI 工具使用情况记录",
        size=9.5,
    )
    c.p("说明：本报告中的运行截图均来自本项目的实际运行界面；文中提到的功能均已在本地环境中实际运行或通过自动化测试验证。")

    doc.save(str(OUT))
    print("saved:", OUT)


if __name__ == "__main__":
    build()
