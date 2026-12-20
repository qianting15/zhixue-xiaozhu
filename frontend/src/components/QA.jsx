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
  const bottomRef = useRef(null)

  async function refreshSessions() {
    try {
      setSessions((await api.sessions()).items)
    } catch (e) {
      setError(e.message)
    }
  }

  useEffect(() => {
    refreshSessions()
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

  async function send(text) {
    const q = (text ?? question).trim()
    if (!q || loading) return
    setError('')
    setQuestion('')
    setMessages((m) => [...m, { id: `tmp-${Date.now()}`, role: 'user', content: q, citations: [] }])
    setLoading(true)
    notify('thinking', '大肥鱼正在翻资料找答案…')
    try {
      const r = await api.ask(q, sessionId)
      setSessionId(r.session_id)
      setMessages((m) => [...m, { id: `a-${Date.now()}`, role: 'assistant', content: r.answer, citations: r.citations, mode: r.mode, rewritten: r.rewritten_query }])
      await refreshSessions()
      onDataChange?.()
      if (r.mode === 'llm') notify('happy', '找到答案啦，还标注了出处哦！')
      else if (r.citations.length) notify('idle', '没配置大模型，先把找到的资料片段给你看～')
      else notify('encourage', '资料里没找到相关内容，换个问法试试？')
    } catch (e) {
      setError(e.message)
      notify('oops', '提问失败，请稍后再试')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h2>💬 智能问答</h2>
          <p className="muted">回答只依据你上传的资料，并给出 [编号] 出处；资料里没有的内容不会编造。</p>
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
          <div className="messages">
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
                    {m.role === 'assistant' && m.mode && (
                      <span className={`tag ${m.mode === 'llm' ? 'ok' : 'warn'}`}>{m.mode === 'llm' ? '大模型作答' : '检索摘录'}</span>
                    )}
                    {m.role === 'assistant' && m.rewritten && (
                      <span className="tag" title="大模型把口语化问题改写成了更适合检索的关键词">检索改写：{m.rewritten}</span>
                    )}
                  </div>
                  <div className="msg-content">{m.content}</div>
                  {m.citations && m.citations.length > 0 && (
                    <details className="citations">
                      <summary>参考出处（{m.citations.length} 条）</summary>
                      {m.citations.map((c) => (
                        <div key={c.n} className="citation">
                          <div className="citation-head">
                            <span>[{c.n}] 《{c.doc_title}》第 {c.seq + 1} 段 · 相关度 {c.score}</span>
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
            {loading && (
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
            <button className="btn primary" disabled={loading || !question.trim()} onClick={() => send()}>发送</button>
          </div>
        </section>
      </div>
    </div>
  )
}
