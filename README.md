# 鲸音学园 · AI 课程学习助手

> 《人工智能技术与应用》课程设计项目 —— AI 智能体综合应用设计方向
>
> 一个把课程资料变成“私人助教”的全栈桌面应用：上传资料 → 检索问答（带出处）→ 自动出题 → 错题本间隔复习 → 学习报告。应用里还有一位叫 **大肥鱼（鲸鱼娘）** 的 Live2D 虚拟形象学习伙伴，会眨眼、呼吸、说话时口型张合，并随你的学习状态切换表情与提示语。

**直接下载 Windows 便携版**：[鲸音学园 v1.2.0 · Windows 便携版 Release](https://github.com/qianting15/zhixue-xiaozhu/releases/tag/v1.2.0)（解压后双击 `鲸音学园.exe` 即可运行）

![首页](docs/screenshots/e2e-home.png)

## 一、功能介绍

| 模块 | 说明 |
| --- | --- |
| 🔑 首次启动引导 | 第一次进入时优先弹出 **大模型配置弹窗**：可填入云端 API Key，也可切换到 **💻 本地大模型** 页签配置本机部署的免费离线模型，或“暂不配置，先跳过”直接用本地降级模式；云端页签附 **DeepSeek 开放平台** 取 Key 链接，本地页签会**自动检测电脑的 CPU / 内存 / 显卡 / 磁盘**并推荐适合下载的模型（含 `ollama pull` 一键复制命令与使用按钮）。 |
| 📚 资料库 | 支持 **PDF / Word(.docx) / PowerPoint(.pptx) / Excel(.xlsx) / TXT / Markdown / 图片**（单个 ≤20MB）与 **网页链接导入**，可**一次选择多个文件批量上传**，也可**粘贴文本导入**；按标题/段落边界切块并建立索引；同名或同内容资料自动去重；查看片段时带**章节目录**可一键跳转；可**重建索引**或删除；保留一键加载示例资料。图片与扫描版 PDF 可选接入 OCR（`rapidocr_onnxruntime`，扫描 PDF 另需 `pymupdf`）。 |
| 💬 智能问答 | **流式输出**（SSE）逐字显示回答，支持随时**停止生成**与**重新回答**；检索升级为 **FTS5 BM25 + 轻量向量余弦的混合检索**；配置大模型后会先把口语化问题**改写为检索关键词**，再由大模型依据片段作答并用 `[编号]` 标注出处；正文中的 `[编号]` 与引用列表的“查看原文”都可以直接跳到资料库对应片段并高亮。支持多会话历史。 |
| 📝 在线自测 | 按所选资料生成选择题 + 简答题 + **Cloze 填空**。配置大模型时由大模型出题（带答案与解析）；未配置时**模板出题**也会从资料定义句生成 **4 选 1 选择题**、简答题与填空。 |
| 🃏 闪卡背诵 | 从资料定义句自动生成术语—释义闪卡，支持翻面、上一张/下一张、打乱顺序、空格/方向键操作，并可导出 **Anki 兼容 CSV**（Front / Back / Tags，带 BOM）。 |
| 🎯 错题专项 | 错题本可一键 **“只练错题”**，或从“在线自测”按知识点范围组一套错题重练卷（`source=wrong`）。 |
| 🔖 错题本 | 答错自动收录；**连续答对 2 次才移出错题本**；按 **1 / 3 / 7 天** 间隔安排下次复习，首页与学习报告会提示“今日待复习”的错题数量。 |
| 📊 学习报告 | 纯 SVG 图表：正确率环形图、近 7 天答题趋势、**按资料统计**、错题知识点分布、**近 12 周学习日历热力图**、**知识点掌握雷达图**；支持设置**每日答题目标**并显示今日进度与连续学习天数；可一键 **导出 PDF 学习报告**；也可把任意资料导出为 **复习提纲**（Markdown / Word .docx）。 |
| 🐋 大肥鱼虚拟形象 | **Live2D 实时渲染**的鲸鱼娘学习伙伴：眨眼、呼吸、视线跟随、**说话口型同步**，思考时冒出问号、答对时开心、答错时打气、出错时流汗；待机偶尔吐泡泡。点击鲸鱼娘会播放与 DSHpet 同款的**点击音效**（`click-duck.wav`，音量 0.5，100ms 节流）；首页大图展示，其他页面右下角常驻，可点击互动；Live2D 加载失败时**退回静态鲸鱼娘立绘**；可在设置中**关闭吉祥物**或**关闭点击音效**。 |
| ⚙️ 设置与数据管理 | 配置任意 OpenAI 兼容接口（DeepSeek、通义千问兼容模式、本地 Ollama 等）并测试连接；**本地大模型部署助手**（检测本机硬件、推荐模型、一键填入 Ollama 配置）；吉祥物显示、点击音效与**深色模式（深海夜潜主题）**开关；**导出 SQLite 数据库备份（.db）**、**清空全部学习数据**。密钥只保存在本机 SQLite。 |
| 🖥️ 原生桌面窗口 | 通过 pywebview + Edge WebView2 以**独立应用窗口**运行（不是浏览器标签页）：自带标题栏，适配高 DPI 缩放，内置后端自动选空闲端口，exe 使用鲸鱼娘图标。 |

**降级模式**：没有填写 API Key 时，问答退回“检索摘录”模式，出题退回“模板出题”模式（含选择题），全部功能仍可演示和运行。

![API Key 引导](docs/screenshots/e2e-keymodal.png)
![资料库](docs/screenshots/e2e-docs.png)
![引用跳转原文](docs/screenshots/e2e-citation-jump.png)
![在线自测](docs/screenshots/e2e-quiz-choice.png)
![错题本](docs/screenshots/e2e-wrongbook.png)
![错题重练](docs/screenshots/e2e-wrong-quiz.png)
![学习报告](docs/screenshots/e2e-stats.png)
![设置](docs/screenshots/e2e-settings.png)
![原生窗口](docs/screenshots/desktop-window.png)

## 二、技术栈

- **前端**：React 18 + Vite 5，纯 CSS 手写界面（**二次元学园风 × 深海风 + 动态梦幻天空背景**：粉蓝紫糖果色、圆角卡片彩色描边、标题渐变大字与贴纸星标，背景有粉彩天空、漂浮云朵、旋转彩虹、闪烁星星、流星与飘落樱花瓣，并叠加与大肥鱼呼应的深海生态：由浅入深的海水渐变、斜射光束、游动的小鱼、漂浮的水母、上升气泡、海床上的海草珊瑚与海星，全部装饰位于内容下方并遵循系统“减少动态效果”设置；**开机 / 结束动画**：启动时播放仿游戏开场的大 Logo 动画（深海底色 + 鲸鱼娘徽章 + 圆环星点 + “鲸音学园”大字 + 进度光条，约 2.5 秒后淡出），关闭原生窗口时由 `desktop.py` 拦截关闭并播放告别动画（鲸鱼娘、“下课啦”与字标，约 1.6 秒后退出）；**全站液态玻璃**：卡片、按钮、输入框、对话气泡、弹窗、图表卡与顶部悬浮“液态玻璃”胶囊导航统一采用半透明毛玻璃背景 + backdrop-filter 实时模糊 + 白色高光描边 + 内阴影，底层海洋光斑透过玻璃被染色模糊）；导航切换、大模型配置弹窗的云端/本地页签与吉祥物开关接入 [青音液态玻璃 Qyin Liquid Glass 2.0](https://github.com/Qyin24/qyin-liquid-glass)（MIT）的玻璃控件内核（`frontend/public/qyin/`）：选中胶囊随页面切换滑动，按住可拖动换页、松手回弹折返，支持方向键切换；吉祥物采用 Live2D Cubism 4 模型 + PIXI.js 渲染（`pixi-live2d-display`）
- **后端**：Python 3.12 + FastAPI + Uvicorn
- **数据存储**：SQLite（本地数据库文件 `data/zhixue.db`，含 FTS5 全文索引）
- **文件解析**：pypdf（PDF）、python-docx（Word）、python-pptx（PPT）、fpdf2（PDF 学习报告）
- **大模型调用**：httpx 直连 OpenAI 兼容 `/chat/completions` 接口，可插拔
- **桌面壳**：pywebview 6（Windows 上使用 WinForms + WebView2 运行时）与 PyInstaller 打包
- **测试**：pytest（后端 38 个用例）+ Vitest + Testing Library（前端 20 个用例）；GitHub Actions CI（`.github/workflows/ci.yml`）自动跑后端/前端测试与前端构建

## 三、快速开始

### 方式一：一键启动（Windows，原生窗口）

双击项目根目录下的 **`启动鲸音学园.bat`**，脚本会自动完成：创建虚拟环境 → 安装依赖 → 构建前端 → 以桌面应用窗口启动（`pythonw.exe desktop.py`）。

### 方式二：手动启动

```powershell
# 1) 后端
cd zhixue-xiaozhu
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000

# 2) 前端（二选一）
#   a. 直接使用已构建好的 frontend/dist（后端会自动托管，浏览器访问 http://127.0.0.1:8000）
#   b. 开发模式：
cd frontend
npm install
npm run dev        # http://127.0.0.1:5173 ，/api 自动代理到 8000
```

### 方式三：桌面原生窗口

```powershell
.\.venv\Scripts\python.exe desktop.py
```

`desktop.py` 会在后台线程启动后端（8000 被占用时自动换空闲端口），等待 `/api/health` 就绪后创建标题为「鲸音学园 · AI 课程学习助手」的原生窗口。若系统缺少 WebView2 运行时或未安装 pywebview，会自动退回系统默认浏览器打开，保证仍可使用。首次体验可在「资料库」点“加载示例资料”，然后直接去「智能问答」提问或「在线自测」出题。接口文档：http://127.0.0.1:8000/docs 。

### 配置大模型（可选）

每次新会话首次打开应用会弹出配置引导（已配置大模型后不再弹出），可当场填入 Key、切换本地大模型或跳过；之后随时可在「设置」中修改。可选的接口：

| 服务 | 接口地址 | 模型名示例 |
| --- | --- | --- |
| DeepSeek（[开放平台获取 Key](https://platform.deepseek.com/api_keys)） | `https://api.deepseek.com/v1` | `deepseek-chat` |
| 通义千问（兼容模式） | `https://dashscope.aliyuncs.com/compatible-mode/v1` | `qwen-plus` |
| 本地 Ollama | `http://127.0.0.1:11434/v1` | `qwen2.5:7b` |

也可以用环境变量 `DEEPSEEK_API_KEY`（或 `LLM_API_KEY`）提供密钥。

**本地部署大模型（免费、离线、无需 API Key）**：在配置弹窗或「设置 → 本地大模型部署助手」中点「检测本机配置并推荐模型」，应用会读取电脑的 CPU、内存、显卡显存与可用磁盘，从内置模型清单中给出适配结论（例如 8GB 显存独显推荐 `qwen2.5:7b`，纯 CPU 8GB 内存推荐 `qwen2.5:3b`）并列出可复制的一键下载命令。按提示安装 [Ollama](https://ollama.com/download) 后，在终端执行 `ollama pull qwen2.5:7b` 下载模型，再回到应用点「使用此模型」（接口地址自动填 `http://127.0.0.1:11434/v1`，API Key 可留空），保存后即可用于问答、查询改写与出题。若已启动 Ollama / LM Studio，应用会自动发现本地服务与已下载模型，可直接选用；接口地址为 `http://127.0.0.1/...` 时后端不要求 API Key。

## 四、项目结构

```
zhixue-xiaozhu/
├─ 启动鲸音学园.bat          一键启动脚本（以原生窗口启动）
├─ desktop.py                桌面版启动器：内置后端 + pywebview 原生窗口 + DPI 适配
├─ 鲸音学园.ico              应用图标（鲸鱼娘头像，多尺寸 ICO）
├─ 鲸音学园.spec             PyInstaller 打包配置
├─ requirements.txt          后端依赖（含 pywebview、python-pptx、fpdf2、pillow）
├─ backend/                  后端（FastAPI）
│  ├─ main.py                API 路由 + 托管前端静态文件
│  ├─ db.py                  SQLite 建表与迁移、数据清空、数据库备份
│  ├─ documents.py           PDF/DOCX/PPTX/TXT/MD 提取、去重、切块、重建索引
│  ├─ retrieval.py           中文分词（字二元 + 英文单词）、FTS5 检索、LIKE 兜底
│  ├─ llm.py                 OpenAI 兼容接口调用与设置读写（云端 / 本地模型自动识别）
│  ├─ hardware.py            本机 CPU/内存/显卡探测、本地推理服务发现与模型推荐
│  ├─ qa.py                  查询改写 + 检索增强问答（提示词、引用、降级）
│  ├─ quiz.py                大模型出题 / 模板出题（含选择题）/ 错题重练 / 判分 / 间隔复习 / 统计
│  └─ export.py              复习提纲（Markdown / Word）与 PDF 学习报告生成
├─ samples/                  示例资料（人工智能导论、数据库系统复习笔记）
├─ tests/                    后端自动化测试（pytest，38 个用例）
├─ frontend/                 前端（React + Vite）
│  ├─ public/live2d/         鲸鱼娘 Live2D 模型（model/）+ 运行时库（vendor/）
│  ├─ public/qyin/           青音液态玻璃控件源码（glass.css / core.js / tabs.js / track.js / switch.js）
│  ├─ public/sounds/click-duck.wav  DSHpet 同款点击音效
│  ├─ public/mascot-fallback.png  静态鲸鱼娘备用立绘
│  ├─ public/favicon.png     页面图标
│  ├─ src/App.jsx            页面框架、导航、全局大肥鱼状态、首次 Key 弹窗与页面联动
│  ├─ src/api.js             接口封装
│  ├─ src/live2d.js          单例 Live2D 渲染器：唯一 PIXI 应用与模型、口型同步、待机动作
│  ├─ src/sound.js           点击音效：单例 Audio、0.5 音量、100ms 节流、开关持久化
│  ├─ src/components/        Home / Docs / QA / Quiz / WrongBook / Stats / Settings / KeyModal / LocalModelPanel / Fish
│  ├─ src/test/              前端测试（Vitest + Testing Library）
│  └─ dist/                  已构建的静态页面与 live2d 资源（由后端托管）
├─ third_party/dsh-whale-girl-live2d/  第三方模型来源的 LICENSE / NOTICE / PROVENANCE 存档
├─ third_party/qyin-liquid-glass/  青音液态玻璃的 MIT 许可与来源说明
├─ third_party/dsh-pet-click-sound/  DSHpet 点击音效的 MIT 许可与来源说明
├─ docs/screenshots/         运行截图
└─ data/zhixue.db            运行后自动生成的数据库文件
```

## 五、接口一览

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/health` | 健康检查与大模型配置状态 |
| GET | `/api/stats` | 学习统计：资料数、片段数、答题数、正确率、待复习错题 `wrong_open` / 今日到期 `due_wrong`、近 7 天答题趋势 `trend`、错题知识点分布 `wrong_tags`、按资料统计 `by_doc`、自测卷数 `quizzes` |
| GET/POST | `/api/documents` | 资料列表 / 上传资料（multipart，支持 PDF/DOCX/PPTX/TXT/MD，同名或同内容 400 去重提示） |
| POST | `/api/documents/text` | 粘贴文本导入 `{title, course, content}` |
| GET | `/api/documents/{id}` | 资料详情与切块列表（`{document, chunks}`） |
| POST | `/api/documents/{id}/reindex` | 用原文重新切块并重建索引 |
| POST | `/api/documents/sample` | 加载示例资料（已存在的跳过） |
| DELETE | `/api/documents/{id}` | 删除资料及其片段、题目与错题 |
| POST | `/api/qa` | 提问 `{question, session_id?}` → 回答、引用、`rewritten_query`、模式（llm/retrieval） |
| GET/DELETE | `/api/sessions`、`/api/sessions/{id}` | 会话列表 / 详情 / 删除 |
| POST | `/api/quizzes` | 生成试卷 `{document_id?, count, wrong_only?, knowledge_tag?}`；`wrong_only=true` 时从错题本组卷 |
| GET | `/api/quizzes`、`/api/quizzes/{id}?with_answer=` | 试卷列表 / 试卷详情（默认不返回答案） |
| POST | `/api/attempts` | 提交作答 `{question_id, user_answer, self_correct?}` → 判分、维护错题本连对次数与下次复习时间 |
| GET | `/api/wrong-questions` | 待复习错题列表（含连对次数 `streak_ok`、下次复习时间 `next_review_at`、是否到期 `due`） |
| GET | `/api/export/{doc_id}?format=md\|docx` | 导出该资料的复习提纲（章节结构 + 核心概念定义 + 错题回顾） |
| GET | `/api/report/pdf` | 导出 PDF 学习报告（含按资料统计、7 天趋势、错题分布与复习计划） |
| GET | `/api/backup` | 下载 SQLite 数据库备份文件 |
| POST | `/api/data/clear` | 清空全部学习数据（资料、题目、答题记录、错题、会话；保留大模型设置） |
| GET/PUT | `/api/settings` | 读取 / 保存大模型设置 |
| POST | `/api/settings/test` | 测试大模型连接 |
| GET | `/api/system` | 本机硬件配置（CPU/内存/显卡/磁盘）、已运行的本地模型服务（Ollama/LM Studio）与推荐下载的模型清单（含适配结论与 `ollama pull` 命令） |

## 六、运行测试

```powershell
# 后端（38 个用例）
.\.venv\Scripts\python.exe -m pytest tests -q

# 前端（20 个用例）
cd frontend
npm test
```

后端覆盖：中文分词与切块、DOCX/PPTX 解析与格式校验、同名去重与重建索引、混合检索字段、查询改写与大模型超时降级、SSE 流式问答（真实增量、无 Key 降级、中途失败）、模板出题（含 4 选 1 选择题与干扰项稳定性）、Cloze 填空生成与自动判分、错题专项组卷、连对 2 次移出与 1/3/7 天间隔复习、统计（趋势、知识点、按资料、热力图、每日目标）、闪卡与 Anki CSV、复习提纲（Markdown/docx）与 PDF 学习报告、Excel 解析、网页链接导入、OCR 缺失提示、数据库备份与清空、本地模型配置与无需 Key 调用、硬件推荐规则、`/api/system`、完整 API 流程。

前端覆盖：首次大模型引导弹窗（链接、跳过、空 Key 校验、保存回调）、本地大模型助手（硬件展示、推荐模型、一键使用、已运行服务发现、失败重试）、首页（待复习提醒横幅、吉祥物开关、降级提示、功能卡数量）、api 请求封装的错误处理。

## 七、设计要点

1. **检索增强生成（RAG）**：中文按“字二元”切词并去掉虚词，写入 FTS5；查询无结果时退回 `LIKE` 模糊匹配；Top-5 片段按 `[编号]` 交给大模型，要求只依据片段作答并标注引用；配置大模型时先做一次低温度的**查询改写**提高召回。
2. **滑动窗口切块**：在 500 字窗口内优先于后半段最近的标题（`#` / “第X章” / “一、”）处断开，否则在句末标点或换行处断开，重叠 80 字；重建索引直接从保存的原文 `raw_text` 重新切块。
3. **宽松解析大模型输出**：出题返回的 JSON 可能带说明文字或代码块，解析器截取最外层 `[ ... ]` 并逐题校验；失败重试一次后回退模板出题。
4. **无 Key 也能出选择题**：模板出题从资料中抽取“X 是指/指的是/是/称为/定义为……”定义句；定义足够多时，以其他知识点的定义作干扰项生成 4 选 1 选择题（按资料+术语固定随机种子保证选项稳定），其余生成简答题。
5. **可降级设计**：所有大模型调用失败（无 Key、网络错误、超时、格式异常）都会退回本地能力，不阻断使用。
6. **软判分**：选择题自动判分；简答题先“对照参考答案”再自评，避免纯字符串比较误判。
7. **错题间隔复习**：答错的题进入错题本；之后每次答对连对次数 +1，连续答对 2 次才移出；暂未移出时下次复习排在 1 天后；连续答错则按 1 → 3 → 7 天逐步拉长复习间隔；错题重练卷复制题目并用 `origin_id` 关联原错题，判分时回写原错题的连对与移出状态。
8. **大肥鱼 Live2D 状态机**：`idle / thinking / happy / encourage / oops` 五种心情由问答、出题、判分结果驱动；模型本身没有内置表情清单，因此在 `beforeModelUpdate` 回调里每帧向 Cubism 参数叠加目标表情权重（问号 / 开心兴奋 / 星星眼 / 流汗，缓动过渡）；同时根据 `ParamMouthOpenY` 做**口型同步**（气泡出现或思考时按正弦包络开合），待机时随机播放吐泡泡动作。
9. **单例 Live2D 渲染器**：同一页面同时创建两个 PIXI WebGL 上下文会导致首个画布空白（`GL_INVALID_OPERATION`）。`live2d.js` 全局只创建一个 PIXI Application 与一个 Live2DModel，按槽位优先级把同一张画布挂到对应容器；加载失败显示静态立绘 `mascot-fallback.png`。
10. **统计图表零依赖**：环形图、趋势柱状图、分布条形图全部用 React 内联 SVG/CSS 手写，不引入图表库，离线可用。
11. **高 DPI 原生窗口**：`desktop.py` 启动时开启 Per-Monitor DPI 感知，按逻辑分辨率计算窗口尺寸与居中位置（pywebview 自行按 DPI 缩放），避免 150% 缩放下页面被放大裁剪。
12. **SQLite 备份与清空**：备份使用 `sqlite3.Connection.backup` 生成一致性副本；清空按外键顺序清理学习数据并重置自增序列，保留大模型设置。

## 八、已知限制

- 图片与扫描版 PDF 的 OCR 是可选能力，需要自行安装 `rapidocr_onnxruntime`（扫描 PDF 另需 `pymupdf`）；安装包未捆绑 OCR 模型，缺少时会给出明确提示。
- 模板出题（无大模型）的题目质量取决于资料中“XX 是指……”句式；选择题干扰项来自资料内其他定义，可能偏简单。
- 模拟考试（计时/整卷评分/难度分层）与 FSRS 自适应调度尚未实现；当前间隔复习仍为 1/3/7 天阶梯，闪卡导出为 CSV 而非 `.apkg` 包。
- 单用户本地应用，暂未实现登录与多用户隔离。
- Live2D 形象依赖 Edge WebView2 运行时与 WebGL：缺失时打包 exe 会退回浏览器模式，网页内则退回静态立绘或文字界面。
- 本机 150% 缩放下已实测源码运行与打包 exe；100%/125% 缩放未单独实测（几何计算为通用公式）。

## 九、Windows 桌面版（exe 打包）

无需安装 Python / Node 的便携版打包方式（PyInstaller，onedir）：

- 启动器源码：`desktop.py`（设置 `ZHIXUE_DB` 为程序旁 `data/zhixue.db`，目录不可写时退回 `%LOCALAPPDATA%\ZhixueXiaozhu\zhixue.db`；端口被占用时自动换空闲端口；内置 uvicorn 以 `log_config=None` 启动，避免打包后日志配置失效）。
- 打包命令（在项目根目录、已安装 pyinstaller 的 venv 中执行）：

  ```powershell
  pyinstaller --noconfirm --clean --onedir --windowed --name "鲸音学园" --icon "鲸音学园.ico" `
    --add-data "frontend/dist;frontend/dist" --add-data "samples;samples" `
    --collect-submodules uvicorn --collect-submodules backend --collect-data docx --collect-all webview desktop.py
  ```

- 产物：`dist/鲸音学园/`（含 `鲸音学园.exe`、`_internal/` 依赖、内置前端 dist 与 live2d 模型、静态备用立绘、示例资料、`使用说明.txt`）。
- 运行 `鲸音学园.exe` 即弹出独立应用窗口（标题「鲸音学园 · AI 课程学习助手」）。

## 十、虚拟形象致谢与许可

- **大肥鱼（鲸鱼娘）虚拟形象**：B 站 @氵六青 的 Live2D 模型（绑定 / 动作 / 表情）；角色形象原作：上善无形「溟月」，女仆鲸鱼娘二设：ZipZipPipe。
- 模型与整合代码取自开源项目 [Andersen216/dsh-whale-girl-live2d](https://github.com/Andersen216/dsh-whale-girl-live2d)：项目代码 MIT（© Andersen216），`assets/model/**` 美术素材为 CC BY-NC-SA 4.0（署名-非商业性使用-相同方式共享），本项目仅用于课程学习与非商业演示，并保留原作者署名。许可全文与来源说明存档于 `third_party/dsh-whale-girl-live2d/`。
- **静态备用立绘**（`mascot-fallback.png`）与**应用图标**（`鲸音学园.ico`、`favicon.png`，取自 Live2D 模型自带 icon）来自同一鲸鱼娘开源素材体系，仅用于非商业课程演示。
- **运行时库**：Live2D Cubism Core for Web（Live2D Inc.，遵循 Live2D Proprietary Software License）、PIXI.js 6.5.10（MIT）、pixi-live2d-display 0.4.0（MIT），随 `frontend/public/live2d/vendor/` 一并分发。
- **液态玻璃控件**：顶部导航、配置弹窗页签与吉祥物开关使用 [Qyin24/qyin-liquid-glass](https://github.com/Qyin24/qyin-liquid-glass) 2.0 的 `glass.css`、`core.js`、`tabs.js`、`track.js`、`switch.js`（MIT，© 2026 Qyin24），原样存放于 `frontend/public/qyin/`；许可全文与说明存档于 `third_party/qyin-liquid-glass/`。本项目未引入其 WebGL 折射模块（`optics.js`），使用其 CSS 分层玻璃与按压/回弹/拖动手感，并叠加自己的海洋蓝配色。
- **点击音效**：点击鲸鱼娘时播放的音效文件 `click-duck.wav` 与播放行为（音量 0.5、100ms 节流、失败静默）取自 [PC2005-cloud/dsh-pet](https://github.com/PC2005-cloud/dsh-pet)（MIT，© 2026 PC2005-cloud），原样存放于 `frontend/public/sounds/click-duck.wav`，许可与说明存档于 `third_party/dsh-pet-click-sound/`。
