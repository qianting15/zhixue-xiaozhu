import React, { useEffect, useRef, useState } from 'react'
import { api } from '../api.js'

const QUICK = ['这份资料的核心知识点有哪些？', '帮我解释一下最重要的概念', '有哪些容易混淆的地方？']

export default function QA({ notify, onDataChange, onViewSource }) {
  const [sessions, setSessions] = useState([])
  const [sessionId, setSessionId] = useState(null)
  const [messages, setMessages] = useState([])
  const [question, setQuestion] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [lastQuestion, setLastQuestion] = useState('')
  const bottomRef = useRef(null)
  const abortRef = useRef(null)

  async function refreshSessions() {
    try {
      setSessions((await api.sessions()).items)
    } catch (e) {
      setError(e.message)
    }
  }

  useEffect(() => {
    refreshSessions()
    return () => abortRef.current?.abort()
  }, [])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading])

  async function openSession(id) {
    setError('')
    setSessionId(id)
    try {
      setMessages((await api.session(id)).messages)
    } catch (e) {
      setError(e.message)
    }
  }

  function newSession() {
    setSessionId(null)
    setMessages([])
    setError('')
    setLastQuestion('')
  }

  async function removeSession(id, e) {
    e.stopPropagation()
    if (!window.confirm('确定删除这个会话吗？')) return
    try {
      await api.deleteSession(id)
      if (id === sessionId) newSession()
      await refreshSessions()
      onDataChange?.()
    } catch (err) {
      setError(err.message)
    }
  }

  async function send(text, { retry = false } = {}) {
    const q = (text ?? question).trim()
    if (!q || loading) return
    setError('')
    if (!retry) {
      setQuestion('')
      setMessages((m) => [...m, { id: `tmp-${Date.now()}`, role: 'user', content: q, citations: [] }])
    }
    setLastQuestion(q)
    const aid = `a-${Date.now()}`
    setMessages((m) => [...m, {
      id: aid, role: 'assistant', content: '', citations: [], mode: '', rewritten: '', streaming: true, retryQuestion: q,
    }])
    setLoading(true)
    notify('thinking', '大肥鱼正在翻资料找答案…')
    const ctrl = new AbortController()
    abortRef.current = ctrl
    let finalMode = ''
    try {
      await api.askStream(q, sessionId, {
        signal: ctrl.signal,
        onMeta: (ev) => {
          if (ev.session_id) setSessionId(ev.session_id)
          setMessages((m) => m.map((x) => (x.id === aid ? {
            ...x, citations: ev.citations || [], mode: ev.mode || '', rewritten: ev.rewritten_query || '',
          } : x)))
        },
        onDelta: (chunk) => {
          setMessages((m) => m.map((x) => (x.id === aid ? { ...x, content: x.content + chunk } : x)))
        },
        onDone: (ev) => {
          finalMode = ev.mode || ''
          setMessages((m) => m.map((x) => (x.id === aid ? {
            ...x,
            content: ev.answer ?? x.content,
            citations: ev.citations || x.citations,
            mode: ev.mode || x.mode,
            rewritten: ev.rewritten_query || x.rewritten,
            streaming: false,
          } : x)))
        },
      })
      await refreshSessions()
      onDataChange?.()
      if (finalMode === 'llm') notify('happy', '找到答案啦，还标注了出处哦！')
      else notify('idle', '没配置大模型，先把找到的资料片段给你看～')
    } catch (err) {
      if (err.name === 'AbortError') {
        setMessages((m) => m.map((x) => (x.id === aid ? {
          ...x, streaming: false, stopped: true,
          content: x.content + (x.content ? '\n\n' : '') + '（已停止生成）',
        } : x)))
        notify('idle', '已停止生成，回答不完整哦')
      } else {
        setError(err.message)
        setMessages((m) => m.map((x) => (x.id === aid ? {
          ...x, streaming: false, stopped: true, content: x.content || `（回答失败：${err.message}）`,
        } : x)))
        notify('oops', '提问失败，请稍后再试')
      }
      await refreshSessions()
    } finally {
      setLoading(false)
      abortRef.current = null
    }
  }

  function stopStreaming() {
    abortRef.current?.abort()
  }

  function renderContent(msg) {
    if (!msg.content) return msg.streaming ? <span className="cursor-blink" aria-label="正在生成" /> : null
    const citeMap = new Map((msg.citations || []).map((c) => [String(c.n), c]))
    return String(msg.content).split(/(\[\d+\])/g).map((part, i) => {
      const m = part.match(/^\[(\d+)\]$/)
      if (m && citeMap.has(m[1])) {
        const c = citeMap.get(m[1])
        return (
          <button key={i} type="button" className="cite-ref" title={`查看出处：${c.doc_title} 第 ${c.seq + 1} 段`}
            onClick={() => onViewSource?.(c.document_id, c.seq)}>
            {part}
          </button>
        )
      }
      return <React.Fragment key={i}>{part}</React.Fragment>
    })
  }

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h2>💬 智能问答</h2>
          <p className="muted">回答只依据你上传的资料，并给出 [编号] 出处；点击正文里的 [编号] 可直接查看原文片段。</p>
        </div>
      </div>

      <div className="qa-layout">
        <aside className="card session-list">
          <button className="btn primary block" onClick={newSession}>＋ 新会话</button>
          {sessions.length === 0 && <p className="muted small">还没有历史会话</p>}
          {sessions.map((s) => (
            <div key={s.id} className={`session-item ${s.id === sessionId ? 'active' : ''}`} onClick={() => openSession(s.id)}>
              <div className="session-title">{s.title}</div>
              <div className="session-meta">
                <span>{s.msg_count} 条消息</span>
                <button className="link danger" onClick={(e) => removeSession(s.id, e)}>删除</button>
              </div>
            </div>
          ))}
        </aside>

        <section className="card chat">
          <div className="messages" aria-live="polite">
            {messages.length === 0 && (
              <div className="chat-empty">
                <div className="chat-empty-icon">🐋</div>
                <p>把不会的问题交给鲸音学园吧！试试这些问题：</p>
                <div className="quick-list">
                  {QUICK.map((q) => (
                    <button key={q} className="chip" onClick={() => send(q)}>{q}</button>
                  ))}
                </div>
              </div>
            )}
            {messages.map((m) => (
              <div key={m.id} className={`msg ${m.role}`}>
                <div className="msg-avatar">{m.role === 'user' ? '🧑‍🎓' : '🐋'}</div>
                <div className="msg-body">
                  <div className="msg-role">
                    {m.role === 'user' ? '我' : '鲸音学园'}
                    {m.role === 'assistant' && m.streaming && <span className="tag warn">生成中…</span>}
                    {m.role === 'assistant' && !m.streaming && m.mode && (
                      <span className={`tag ${m.mode === 'llm' ? 'ok' : 'warn'}`}>{m.mode === 'llm' ? '大模型作答' : '检索摘录'}</span>
                    )}
                    {m.role === 'assistant' && m.rewritten && (
                      <span className="tag" title="大模型把口语化问题改写成了更适合检索的关键词">检索改写：{m.rewritten}</span>
                    )}
                  </div>
                  <div className="msg-content">{renderContent(m)}</div>
                  {m.role === 'assistant' && m.stopped && (
                    <div className="msg-actions">
                      <button className="link small" onClick={() => send(m.retryQuestion || lastQuestion, { retry: true })}>
                        ↻ 重新回答
                      </button>
                    </div>
                  )}
                  {m.citations && m.citations.length > 0 && (
                    <details className="citations">
                      <summary>参考出处（{m.citations.length} 条）</summary>
                      {m.citations.map((c) => (
                        <div key={c.n} className="citation">
                          <div className="citation-head">
                            <span>
                              [{c.n}] 《{c.doc_title}》第 {c.seq + 1} 段 · 相关度 {typeof c.score === 'number' ? c.score.toFixed(2) : c.score}
                              {c.method === 'hybrid' && <span className="tag subtle">混合检索</span>}
                            </span>
                            <button className="link small" onClick={() => onViewSource?.(c.document_id, c.seq)}>查看原文</button>
                          </div>
                          <div className="citation-text">{c.text}</div>
                        </div>
                      ))}
                    </details>
                  )}
                </div>
              </div>
            ))}
            {loading && !messages.some((m) => m.streaming) && (
              <div className="msg assistant">
                <div className="msg-avatar">🐋</div>
                <div className="msg-body"><div className="typing"><span /><span /><span /></div></div>
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          {error && <div className="error">{error}</div>}
          <div className="chat-input">
            <textarea
              rows={2}
              placeholder="输入你的问题，按 Enter 发送，Shift+Enter 换行"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault()
                  send()
                }
              }}
            />
            {loading ? (
              <button className="btn stop-btn" onClick={stopStreaming}>停止生成</button>
            ) : (
              <button className="btn primary" disabled={!question.trim()} onClick={() => send()}>发送</button>
            )}
          </div>
        </section>
      </div>
    </div>
  )
}
