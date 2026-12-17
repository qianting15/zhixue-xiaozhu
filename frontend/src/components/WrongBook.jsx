import React, { useEffect, useState } from 'react'
import { api } from '../api.js'

const LETTERS = ['A', 'B', 'C', 'D']

export default function WrongBook({ notify, onDataChange, onPractice }) {
  const [items, setItems] = useState([])
  const [doing, setDoing] = useState({})
  const [result, setResult] = useState({})
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function refresh() {
    try {
      setItems((await api.wrongQuestions()).items)
    } catch (e) {
      setError(e.message)
    }
  }

  useEffect(() => {
    refresh()
  }, [])

  async function practiceAll() {
    if (!items.length) return
    setBusy(true)
    setError('')
    try {
      const q = await api.wrongQuiz(null, items.length)
      notify('encourage', `错题专项练习准备好啦，共 ${q.questions.length} 题，加油！`)
      onPractice?.(q)
    } catch (e) {
      setError(e.message)
      notify('oops', e.message || '生成错题练习失败')
    } finally {
      setBusy(false)
    }
  }

  async function submit(q, selfCorrect) {
    const value = doing[q.id] || ''
    if (q.type === 'choice' && !value) return setError('请先选择一个选项')
    setError('')
    try {
      const r = await api.attempt(q.id, value, q.type === 'choice' ? null : selfCorrect)
      setResult((x) => ({ ...x, [q.id]: r }))
      onDataChange?.()
      if (r.is_correct && r.resolved_from_wrong) {
        notify('happy', '答对啦！连续 2 次答对，这道题已移出错题本 🎉')
        setTimeout(refresh, 900)
      } else if (r.is_correct) {
        notify('encourage', `连对 ${r.streak_ok}/2 次，下次按计划再来复习一次就移出错题本啦～`, 6000)
        setDoing((d) => { const n = { ...d }; delete n[q.id]; return n })
        setTimeout(() => {
          setResult((x) => { const n = { ...x }; delete n[q.id]; return n })
          refresh()
        }, 1300)
      } else {
        notify('encourage', '还是不对哦，再看看参考答案和解析吧～')
      }
    } catch (e) {
      setError(e.message)
    }
  }

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h2>🔖 错题本</h2>
          <p className="muted">答错的题会自动收录；连续答对 2 次才会移出错题本，并按 1 / 3 / 7 天的节奏安排间隔复习。</p>
        </div>
        <div className="head-actions">
          <span className="badge">共 {items.length} 题待复习</span>
          <button className="btn primary" onClick={practiceAll} disabled={busy || !items.length}>
            {busy ? '准备中…' : `只练错题（${items.length} 题）`}
          </button>
        </div>
      </div>
      {error && <div className="error">{error}</div>}

      {items.length === 0 && (
        <div className="card empty">
          <div className="empty-icon">🎉</div>
          错题本是空的！去「在线自测」做一套题吧，答错的题会出现在这里。
        </div>
      )}

      <div className="question-list">
        {items.map((q) => {
          const r = result[q.id]
          const isChoice = q.type === 'choice'
          return (
            <div key={q.id} className="card question wrong-card">
              <div className="question-head">
                <span className="q-no">错</span>
                <span className="q-stem">{q.stem}</span>
                <span className="tag">{[q.doc_title, q.quiz_title].filter(Boolean).slice(0, 1).join('') || (isChoice ? '选择题' : '简答题')}</span>
              </div>
              <div className="wrong-meta muted small">
                <span>错 {q.wrong_count} 次</span>
                {q.knowledge_tag && <span className="tag">{q.knowledge_tag}</span>}
                <span>
                  {q.streak_ok > 0
                    ? `已连对 ${q.streak_ok}/2 次，下次复习 ${q.next_review_at ? q.next_review_at.slice(0, 10) : '明天'}`
                    : q.due
                      ? '今日待复习'
                      : q.next_review_at
                        ? `下次复习：${q.next_review_at.slice(0, 10)}（间隔复习）`
                        : '今日待复习，连续答对 2 次后移出错题本'}
                </span>
              </div>

              {isChoice ? (
                <div className="options">
                  {q.options.map((opt, i) => {
                    const letter = LETTERS[i]
                    const picked = doing[q.id] === letter
                    let cls = 'option'
                    if (picked) cls += ' picked'
                    if (r && letter === q.answer) cls += ' correct'
                    if (r && picked && !r.is_correct) cls += ' bad'
                    return (
                      <button key={letter} className={cls} disabled={!!r} onClick={() => setDoing((d) => ({ ...d, [q.id]: letter }))}>
                        <span className="opt-letter">{letter}</span>
                        <span>{opt}</span>
                      </button>
                    )
                  })}
                </div>
              ) : (
                <textarea
                  rows={2}
                  className="short-input"
                  placeholder="重新作答一遍吧"
                  value={doing[q.id] || ''}
                  onChange={(e) => setDoing((d) => ({ ...d, [q.id]: e.target.value }))}
                />
              )}

              {r && (
                <div className="answer-box">
                  <div><b>参考答案：</b>{isChoice ? `${q.answer}. ${q.options[LETTERS.indexOf(q.answer)] ?? ''}` : q.answer}</div>
                  {q.explanation && <div><b>解析：</b>{q.explanation}</div>}
                </div>
              )}
              {!r && (
                <details className="citations">
                  <summary>查看参考答案与解析（先自己想一想哦）</summary>
                  <div className="answer-box">
                    <div><b>参考答案：</b>{isChoice ? `${q.answer}. ${q.options[LETTERS.indexOf(q.answer)] ?? ''}` : q.answer}</div>
                    {q.explanation && <div><b>解析：</b>{q.explanation}</div>}
                  </div>
                </details>
              )}

              <div className="question-foot">
                {r ? (
                  <span className={`verdict ${r.is_correct ? 'ok' : 'bad'}`}>
                    {r.is_correct
                      ? r.resolved_from_wrong
                        ? '✅ 回答正确，已移出错题本'
                        : `✅ 回答正确（已连对 ${r.streak_ok}/2 次，还需再答对一次）`
                      : '❌ 仍然不对，再试试'}
                  </span>
                ) : isChoice ? (
                  <button className="btn primary" onClick={() => submit(q, null)}>提交作答</button>
                ) : (
                  <>
                    <span className="muted small">与参考答案对照后自评：</span>
                    <button className="btn ok" onClick={() => submit(q, true)}>我答对了</button>
                    <button className="btn danger" onClick={() => submit(q, false)}>我答错了</button>
                  </>
                )}
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
