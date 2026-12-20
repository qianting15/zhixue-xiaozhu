import React, { useEffect, useRef, useState } from 'react'
import { api } from '../api.js'

export default function Docs({ docs, refresh, notify, focus, onFocusDone }) {
  const [files, setFiles] = useState([])
  const [title, setTitle] = useState('')
  const [course, setCourse] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [dragOver, setDragOver] = useState(false)
  const [pasteOpen, setPasteOpen] = useState(false)
  const [pasteTitle, setPasteTitle] = useState('')
  const [pasteCourse, setPasteCourse] = useState('')
  const [pasteText, setPasteText] = useState('')
  const [urlOpen, setUrlOpen] = useState(false)
  const [url, setUrl] = useState('')
  const [urlTitle, setUrlTitle] = useState('')
  const [urlCourse, setUrlCourse] = useState('')
  const [detail, setDetail] = useState(null)
  const [highlight, setHighlight] = useState(null)
  const inputRef = useRef(null)

  async function upload(e) {
    e?.preventDefault()
    if (!files.length) return setError('请先选择文件（可一次选择多个）')
    setBusy(true)
    setError('')
    const ok = []
    const failed = []
    notify('thinking', `大肥鱼正在阅读 ${files.length} 份资料…`)
    for (const f of files) {
      try {
        const doc = await api.uploadDocument(f, files.length === 1 ? title : '', course)
        ok.push(doc)
      } catch (err) {
        failed.push(`${f.name}：${err.message}`)
      }
    }
    await refresh()
    setBusy(false)
    if (ok.length) {
      notify('happy', `读完 ${ok.length} 份资料啦！共整理出 ${ok.reduce((n, d) => n + d.chunk_count, 0)} 个知识片段`)
      setFiles([])
      setTitle('')
      setCourse('')
      if (inputRef.current) inputRef.current.value = ''
    }
    if (failed.length) {
      setError(failed.join('；'))
      if (!ok.length) notify('oops', '这些文件大肥鱼没读懂…')
    }
  }

  async function importPaste(e) {
    e?.preventDefault()
    if (!pasteTitle.trim() || !pasteText.trim()) return setError('请填写标题和正文内容')
    setBusy(true)
    setError('')
    try {
      const doc = await api.importText(pasteTitle.trim(), pasteCourse.trim(), pasteText)
      await refresh()
      notify('happy', `已保存《${doc.title}》，整理出 ${doc.chunk_count} 个知识片段`)
      setPasteTitle('')
      setPasteCourse('')
      setPasteText('')
      setPasteOpen(false)
    } catch (err) {
      setError(err.message)
      notify('oops', '粘贴的资料没能保存…')
    } finally {
      setBusy(false)
    }
  }

  async function loadSamples() {
    setBusy(true)
    setError('')
    notify('thinking', '大肥鱼正在搬来示例资料…')
    try {
      const r = await api.loadSamples()
      await refresh()
      if (r.loaded.length) notify('happy', `已加载示例资料：${r.loaded.map((d) => d.title).join('、')}`)
      else notify('idle', '示例资料已经在资料库里啦～')
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function importUrl(e) {
    e?.preventDefault()
    if (!/^https?:\/\//i.test(url.trim())) return setError('请输入以 http:// 或 https:// 开头的网页地址')
    setBusy(true)
    setError('')
    notify('thinking', '大肥鱼正在读取这个网页…')
    try {
      const doc = await api.importUrl(url.trim(), urlTitle.trim(), urlCourse.trim())
      await refresh()
      notify('happy', `已导入网页《${doc.title}》，整理出 ${doc.chunk_count} 个知识片段`)
      setUrl('')
      setUrlTitle('')
      setUrlCourse('')
      setUrlOpen(false)
    } catch (err) {
      setError(err.message)
      notify('oops', '这个网页没能读取成功…')
    } finally {
      setBusy(false)
    }
  }

  async function remove(doc) {
    if (!window.confirm(`确定删除《${doc.title}》吗？其知识片段与对应自测卷也会一起删除。`)) return
    try {
      await api.deleteDocument(doc.id)
      await refresh()
      if (detail && detail.document.id === doc.id) setDetail(null)
      notify('idle', '资料已删除')
    } catch (err) {
      setError(err.message)
    }
  }

  async function reindex(doc) {
    if (!window.confirm(`确定按当前切块规则重新切分《${doc.title}》吗？原有知识片段会重建，自测卷不受影响。`)) return
    setBusy(true)
    setError('')
    try {
      const r = await api.reindexDocument(doc.id)
      await refresh()
      notify('happy', `《${doc.title}》已重建索引，现在有 ${r.chunk_count} 个知识片段`)
      if (detail && detail.document.id === doc.id) setDetail(await api.documentDetail(doc.id))
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function openDetail(doc, seq = null) {
    setError('')
    setHighlight(seq)
    try {
      const d = await api.documentDetail(doc.id)
      setDetail(d)
      requestAnimationFrame(() => {
        if (seq == null) return
        const el = document.getElementById(`chunk-${seq}`)
        el?.scrollIntoView({ behavior: 'smooth', block: 'center' })
      })
    } catch (err) {
      setError(err.message)
    }
  }

  function jumpToChunk(seq) {
    setHighlight(seq)
    document.getElementById(`chunk-${seq}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' })
  }

  /* 从问答引用跳转过来：自动打开对应资料并定位到片段 */
  useEffect(() => {
    if (!focus) return
    const doc = docs.find((d) => d.id === focus.documentId)
    if (!doc) return
    openDetail(doc, focus.seq).finally(() => onFocusDone?.())
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [focus, docs.length])

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h2>📚 资料库</h2>
          <p className="muted">支持 PDF、Word(.docx)、PPT(.pptx)、Excel(.xlsx)、TXT、Markdown、图片，以及网页链接导入；单个文件不超过 20MB，可一次选择多个文件批量上传。</p>
        </div>
        <div className="head-actions">
          <button className="btn" onClick={() => setUrlOpen((v) => !v)}>{urlOpen ? '收起链接导入' : '🔗 网页链接导入'}</button>
          <button className="btn" onClick={() => setPasteOpen((v) => !v)}>{pasteOpen ? '收起文本导入' : '✏️ 粘贴文本导入'}</button>
          <button className="btn" onClick={loadSamples} disabled={busy}>✨ 加载示例资料</button>
        </div>
      </div>

      {urlOpen && (
        <form className="card paste-form" onSubmit={importUrl}>
          <div className="paste-row">
            <input placeholder="网页地址（必填，http:// 或 https://）" value={url} onChange={(e) => setUrl(e.target.value)} />
            <input placeholder="标题（可选，默认用网页标题）" value={urlTitle} onChange={(e) => setUrlTitle(e.target.value)} />
            <input placeholder="课程（可选）" value={urlCourse} onChange={(e) => setUrlCourse(e.target.value)} />
          </div>
          <div className="paste-foot">
            <span className="hint">系统会抓取网页正文（不含脚本与样式），自动切块并建立检索索引；需要登录或纯前端渲染的页面可能无法提取正文。</span>
            <button className="btn primary" type="submit" disabled={busy}>{busy ? '读取中…' : '抓取网页并建立索引'}</button>
          </div>
        </form>
      )}

      {pasteOpen && (
        <form className="card paste-form" onSubmit={importPaste}>
          <div className="paste-row">
            <input placeholder="标题（必填）" value={pasteTitle} onChange={(e) => setPasteTitle(e.target.value)} />
            <input placeholder="课程（可选）" value={pasteCourse} onChange={(e) => setPasteCourse(e.target.value)} />
          </div>
          <textarea rows={5} placeholder="把课件或笔记的文字粘贴到这里，系统会像上传文件一样切块并建立检索索引" value={pasteText} onChange={(e) => setPasteText(e.target.value)} />
          <div className="paste-foot">
            <button className="btn primary" type="submit" disabled={busy}>{busy ? '保存中…' : '保存并建立索引'}</button>
          </div>
        </form>
      )}

      <form
        className={`card upload ${dragOver ? 'drag' : ''}`}
        onSubmit={upload}
        onDragOver={(e) => { e.preventDefault(); setDragOver(true) }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => { e.preventDefault(); setDragOver(false); setFiles(Array.from(e.dataTransfer.files || [])) }}
      >
        <div className="upload-row">
          <label className="file-pick">
            <input
              ref={inputRef}
              type="file"
              multiple
              accept=".pdf,.docx,.pptx,.xlsx,.txt,.md,.markdown,.png,.jpg,.jpeg"
              onChange={(e) => setFiles(Array.from(e.target.files || []))}
            />
            <span>{files.length ? `📄 已选 ${files.length} 个文件：${files.map((f) => f.name).join('、')}` : '📂 点击或拖拽一个/多个文件到这里'}</span>
          </label>
          <input placeholder={files.length > 1 ? '批量上传时标题默认用文件名' : '标题（可选，默认用文件名）'} value={title} disabled={files.length > 1} onChange={(e) => setTitle(e.target.value)} />
          <input placeholder="课程（可选，如：人工智能导论）" value={course} onChange={(e) => setCourse(e.target.value)} />
          <button className="btn primary" type="submit" disabled={busy || !files.length}>{busy ? '处理中…' : files.length > 1 ? `上传 ${files.length} 个文件` : '上传并建立索引'}</button>
        </div>
        <p className="hint">提示：图片与扫描版 PDF 需要安装可选的 OCR 组件（rapidocr_onnxruntime，扫描 PDF 另需 pymupdf）后才能识别；同名或内容相同的资料会自动去重。</p>
        {error && <div className="error">{error}</div>}
      </form>

      <div className="doc-grid">
        {docs.length === 0 && <div className="empty card">资料库还是空的。上传一份课件或笔记，或者先点右上角“加载示例资料”体验一下。</div>}
        {docs.map((d) => (
          <div key={d.id} className="card doc-card">
            <div className="doc-title">📄 {d.title}</div>
            <div className="doc-meta">
              <span>{d.course || '未分类课程'}</span>
              <span>·</span>
              <span>{d.chunk_count} 个片段</span>
              <span>·</span>
              <span>{(d.size / 1024).toFixed(1)} KB</span>
            </div>
            <div className="doc-foot">
              <span className="muted small">格式：{(d.filetype || '').toUpperCase()}</span>
              <div className="doc-actions">
                <button className="btn small" onClick={() => openDetail(d)}>查看片段</button>
                <button className="btn small" onClick={() => reindex(d)} disabled={busy}>重建索引</button>
                <button className="btn danger small" onClick={() => remove(d)}>删除</button>
              </div>
            </div>
          </div>
        ))}
      </div>

      {detail && (
        <div className="modal-mask" role="dialog" aria-modal="true" aria-label="资料片段" onClick={() => { setDetail(null); setHighlight(null) }}>
          <div className="card doc-modal" onClick={(e) => e.stopPropagation()}>
            <div className="doc-modal-head">
              <div>
                <h3>📄 {detail.document.title}</h3>
                <p className="muted small">{detail.document.course || '未分类课程'} · 共 {detail.chunks.length} 个知识片段 · 切块后可直接索引检索</p>
              </div>
              <button className="btn small" onClick={() => { setDetail(null); setHighlight(null) }}>关闭</button>
            </div>
            {detail.toc && detail.toc.length > 0 && (
              <div className="doc-toc" aria-label="资料目录">
                <span className="doc-toc-label">目录</span>
                {detail.toc.map((item) => (
                  <button key={item.seq} className={`toc-item ${highlight === item.seq ? 'active' : ''}`}
                    onClick={() => jumpToChunk(item.seq)} title={item.title}>
                    {item.title}
                  </button>
                ))}
              </div>
            )}
            <div className="chunk-list">
              {detail.chunks.map((c) => (
                <div key={c.seq} id={`chunk-${c.seq}`} className={`chunk-item ${highlight === c.seq ? 'active' : ''}`}>
                  <div className="chunk-head">第 {c.seq + 1} 段</div>
                  <div className="chunk-text">{c.text}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
