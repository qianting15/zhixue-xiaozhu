import React, { useEffect, useState } from 'react'
import { api } from '../api.js'

const LETTERS = ['A', 'B', 'C', 'D']
const SOURCE_LABEL = { llm: '大模型出题', template: '模板出题', wrong: '错题重练' }

export default function Quiz({ docs, notify, onDataChange, onGoDocs, initialQuiz, onInitialConsumed }) {
  const [history, setHistory] = useState([])
  const [docId, setDocId] = useState('')
  const [count, setCount] = useState(5)
  const [quiz, setQuiz] = useState(null)
  const [answers, setAnswers] = useState({})
  const [revealed, setRevealed] = useState({})
  const [graded, setGraded] = useState({})
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [tagStats, setTagStats] = useState({ wrong_open: 0, wrong_tags: [] })
  const [tag, setTag] = useState('')

  async function refreshHistory() {
    try {
      setHistory((await api.quizzes()).items)
    } catch (e) {
      setError(e.message)
    }
  }

  useEffect(() => {
    refreshHistory()
    api.stats().then((s) => setTagStats({ wrong_open: s.wrong_open || 0, wrong_tags: s.wrong_tags || [] })).catch(() => {})
  }, [])

  useEffect(() => {
    if (!initialQuiz) return
    startQuiz(initialQuiz)
    onInitialConsumed?.()
    refreshHistory()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialQuiz])

  useEffect(() => {
    if (!docId && docs.length) setDocId(String(docs[0].id))
  }, [docs, docId])

  async function generate() {
    if (!docId) return setError('请先在资料库上传资料')
    setBusy(true)
    setError('')
    notify('thinking', '大肥鱼正在出题…')
    try {
      const q = await api.createQuiz(Number(docId), count)
      startQuiz(q)
      refreshHistory()
      onDataChange?.()
      notify('happy', `出好 ${q.questions.length} 道题啦，加油！`)
    } catch (e) {
      setError(e.message)
      notify('oops', '出题失败了')
    } finally {
      setBusy(false)
    }
  }

  function startQuiz(q) {
    setQuiz(q)
    setAnswers({})
    setRevealed({})
    setGraded({})
    setError('')
  }

  async function openHistory(id) {
    setError('')
    try {
      const q = await api.quiz(id)
      startQuiz(q)
    } catch (e) {
      setError(e.message)
    }
  }

  async function startWrongQuiz() {
    setBusy(true)
    setError('')
    notify('thinking', '大肥鱼正在整理错题…')
    try {
      const q = await api.wrongQuiz(tag || null, count)
      startQuiz(q)
      refreshHistory()
      onDataChange?.()
      notify('encourage', `错题专项练习准备好啦，共 ${q.questions.length} 题，加油！`)
    } catch (e) {
      setError(e.message)
      notify('oops', e.message || '错题重练生成失败')
    } finally {
      setBusy(false)
    }
  }

  async function grade(q, value, selfCorrect) {
    try {
      const r = await api.attempt(q.id, value ?? answers[q.id] ?? '', selfCorrect)
      setGraded((g) => ({ ...g, [q.id]: { ...r, userAnswer: value ?? answers[q.id] ?? '' } }))
      onDataChange?.()
      if (r.is_correct) {
        if (r.resolved_from_wrong) notify('happy', '太棒了！连续答对，这道题已移出错题本 🎉', 6000)
        else if (r.in_wrong_book) notify('encourage', `连对 ${r.streak_ok}/2 次，再答对一次就移出错题本啦！`, 6000)
        else notify('happy', '答对啦，干得漂亮！')
      } else notify('encourage', '答错了没关系，已收进错题本～')
      return r
    } catch (e) {
      setError(e.message)
      return null
    }
  }

  function submitChoices() {
    const pending = quiz.questions.filter((q) => q.type === 'choice' && !graded[q.id])
    const unanswered = pending.filter((q) => !answers[q.id])
    if (unanswered.length) {
      setError(`还有 ${unanswered.length} 道选择题没有作答`)
      return
    }
    setError('')
    pending.forEach((q) => grade(q, answers[q.id], null))
  }

  async function selfGrade(q, ok) {
    await grade(q, answers[q.id] || '', ok)
  }

  function reveal(q) {
    setRevealed((r) => ({ ...r, [q.id]: true }))
  }

  // ---------------- 设置页 ----------------
  if (!quiz) {
    return (
      <div className="page">
        <div className="page-head">
          <div>
            <h2>📝 在线自测</h2>
            <p className="muted">从资料中抽取知识点生成选择题和简答题；答错的题会自动进入错题本。</p>
          </div>
        </div>

        <div className="card quiz-setup">
          {docs.length === 0 ? (
            <div className="empty-inline">
              还没有资料，先去资料库上传或加载示例资料吧。
              <button className="btn primary" onClick={onGoDocs}>去资料库</button>
            </div>
          ) : (
            <>
              <label>
                选择资料
                <select value={docId} onChange={(e) => setDocId(e.target.value)}>
                  {docs.map((d) => (
                    <option key={d.id} value={d.id}>{d.title}（{d.chunk_count} 段）</option>
                  ))}
                </select>
              </label>
              <label>
                题目数量
                <select value={count} onChange={(e) => setCount(Number(e.target.value))}>
                  {[3, 5, 8].map((n) => <option key={n} value={n}>{n} 题</option>)}
                </select>
              </label>
              <button className="btn primary" onClick={generate} disabled={busy}>{busy ? '出题中…' : '开始出题'}</button>
            </>
          )}
        </div>
        {error && <div className="error">{error}</div>}

        <div className="card quiz-setup quiz-wrong-setup">
          <div className="wrong-setup-head">
            <b>🔖 错题专项练习</b>
            <span className="muted small">当前有 {tagStats.wrong_open} 道待复习错题；连续答对 2 次才会移出错题本。</span>
          </div>
          <div className="wrong-setup-row">
            <label>
              知识点范围
              <select value={tag} onChange={(e) => setTag(e.target.value)}>
                <option value="">全部错题</option>
                {tagStats.wrong_tags.map((t) => (
                  <option key={t.tag} value={t.tag}>{t.tag}（{t.count} 题）</option>
                ))}
              </select>
            </label>
            <label>
              题目数量
              <select value={count} onChange={(e) => setCount(Number(e.target.value))}>
                {[3, 5, 8].map((n) => <option key={n} value={n}>{n} 题</option>)}
              </select>
            </label>
            <button className="btn primary" onClick={startWrongQuiz} disabled={busy || tagStats.wrong_open === 0}>
              {busy ? '准备中…' : '开始错题重练'}
            </button>
          </div>
          {tagStats.wrong_open === 0 && <p className="hint">错题本目前是空的，先做几套题再来专项练习吧。</p>}
        </div>

        <h3 className="section-title">历史试卷</h3>
        {history.length === 0 && <div className="empty card">还没有自测记录，先从上面生成一套卷子吧。</div>}
        <div className="history-list">
          {history.map((h) => (
            <div key={h.id} className="card history-item" onClick={() => openHistory(h.id)}>
              <div>
                <div className="history-title">{h.title}</div>
                <div className="muted small">{h.doc_title} · {h.question_count} 题 · {h.created_at?.replace('T', ' ').slice(0, 16)}</div>
              </div>
              <span className={`tag ${h.source === 'llm' ? 'ok' : h.source === 'wrong' ? 'info' : 'warn'}`}>{SOURCE_LABEL[h.source] || '模板出题'}</span>
            </div>
          ))}
        </div>
      </div>
    )
  }

  // ---------------- 答题页 ----------------
  const total = quiz.questions.length
  const doneCount = Object.keys(graded).length
  const correctCount = Object.values(graded).filter((g) => g.is_correct).length
  const choicePending = quiz.questions.some((q) => q.type === 'choice' && !graded[q.id])

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h2>📝 {quiz.title}</h2>
          <p className="muted">
            共 {total} 题 · <span className={`tag ${quiz.source === 'llm' ? 'ok' : quiz.source === 'wrong' ? 'info' : 'warn'}`}>{SOURCE_LABEL[quiz.source] || '模板出题'}</span>
            {quiz.source === 'template' && ' 未配置大模型时，系统从资料原文中生成简答题与选择题。'}
            {quiz.source === 'wrong' && ' 从错题本中抽取题目重新练习，连续答对 2 次后移出错题本。'}
          </p>
        </div>
        <button className="btn" onClick={() => { setQuiz(null); refreshHistory() }}>返回试卷列表</button>
      </div>

      {doneCount === total && (
        <div className="card result-banner">
          <div className="result-score">{correctCount} / {total}</div>
          <div>
            <div className="result-title">{correctCount === total ? '全对！太厉害了！' : correctCount >= total / 2 ? '不错，再把错题巩固一下～' : '别灰心，去错题本多练几遍吧！'}</div>
            <div className="muted small">本次答对 {correctCount} 题，答错 {total - correctCount} 题</div>
          </div>
        </div>
      )}
      {error && <div className="error">{error}</div>}

      <div className="question-list">
        {quiz.questions.map((q, idx) => {
          const g = graded[q.id]
          const isChoice = q.type === 'choice'
          const showAnswer = g || revealed[q.id]
          return (
            <div key={q.id} className={`card question ${g ? (g.is_correct ? 'right' : 'wrong') : ''} ${q.type}`}>
              <div className="question-head">
                <span className="q-no">{idx + 1}</span>
                <span className="q-stem">{q.stem}</span>
                <span className="tag">{isChoice ? '选择题' : '简答题'}</span>
              </div>
              {q.knowledge_tag && <div className="q-tag muted small">知识点：{q.knowledge_tag}</div>}

              {isChoice ? (
                <div className="options">
                  {q.options.map((opt, i) => {
                    const letter = LETTERS[i]
                    const picked = answers[q.id] === letter
                    let cls = 'option'
                    if (picked) cls += ' picked'
                    if (g && letter === q.answer) cls += ' correct'
                    if (g && picked && !g.is_correct) cls += ' bad'
                    return (
                      <button key={letter} className={cls} disabled={!!g} onClick={() => setAnswers((a) => ({ ...a, [q.id]: letter }))}>
                        <span className="opt-letter">{letter}</span>
                        <span>{opt}</span>
                      </button>
                    )
                  })}
                </div>
              ) : (
                !g && (
                  <textarea
                    rows={3}
                    className="short-input"
                    placeholder="写下你的答案（也可以先自己想，再对照参考答案自评）"
                    value={answers[q.id] || ''}
                    onChange={(e) => setAnswers((a) => ({ ...a, [q.id]: e.target.value }))}
                  />
                )
              )}

              {showAnswer && (
                <div className="answer-box">
                  <div><b>参考答案：</b>{isChoice ? `${q.answer}. ${q.options[LETTERS.indexOf(q.answer)] ?? ''}` : q.answer}</div>
                  {q.explanation && <div><b>解析：</b>{q.explanation}</div>}
                </div>
              )}

              <div className="question-foot">
                {g ? (
                  <span className={`verdict ${g.is_correct ? 'ok' : 'bad'}`}>
                    {g.is_correct
                      ? g.resolved_from_wrong
                        ? '✅ 回答正确（已移出错题本）'
                        : g.in_wrong_book
                          ? `✅ 回答正确（已连对 ${g.streak_ok}/2 次，再答对一次移出错题本）`
                          : '✅ 回答正确'
                      : '❌ 回答错误，已加入错题本'}
                  </span>
                ) : isChoice ? (
                  <span className="muted small">选择题交卷后自动判分</span>
                ) : (
                  <>
                    {!revealed[q.id] && <button className="btn" onClick={() => reveal(q)}>对照参考答案</button>}
                    {revealed[q.id] && !g && (
                      <>
                        <span className="muted small">对照参考答案后自评：</span>
                        <button className="btn ok" onClick={() => selfGrade(q, true)}>我答对了</button>
                        <button className="btn danger" onClick={() => selfGrade(q, false)}>我答错了</button>
                      </>
                    )}
                  </>
                )}
              </div>
            </div>
          )
        })}
      </div>

      {choicePending && (
        <div className="submit-bar">
          <span className="muted small">已判分 {doneCount} / {total}</span>
          <button className="btn primary big" onClick={submitChoices}>提交选择题</button>
        </div>
      )}
    </div>
  )
}
