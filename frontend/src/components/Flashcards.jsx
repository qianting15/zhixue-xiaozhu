import React, { useEffect, useState } from 'react'
import { api } from '../api.js'

export default function Flashcards({ docs, notify }) {
  const [docId, setDocId] = useState('')
  const [cards, setCards] = useState([])
  const [idx, setIdx] = useState(0)
  const [back, setBack] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function load(id = docId) {
    setBusy(true)
    setError('')
    try {
      const r = await api.flashcards(id)
      setCards(r.items || [])
      setIdx(0)
      setBack(false)
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  useEffect(() => {
    load('')
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const card = cards[idx]

  function move(step) {
    if (!cards.length) return
    setIdx((i) => (i + step + cards.length) % cards.length)
    setBack(false)
  }

  function shuffle() {
    if (cards.length < 2) return
    const copy = [...cards]
    for (let i = copy.length - 1; i > 0; i -= 1) {
      const j = Math.floor(Math.random() * (i + 1))
      ;[copy[i], copy[j]] = [copy[j], copy[i]]
    }
    setCards(copy)
    setIdx(0)
    setBack(false)
    notify('happy', '闪卡顺序已经打乱啦～')
  }

  function onKeyDown(e) {
    if (e.target.tagName === 'INPUT' || e.target.tagName === 'SELECT') return
    if (e.code === 'Space') {
      e.preventDefault()
      setBack((v) => !v)
    } else if (e.code === 'ArrowRight') {
      move(1)
    } else if (e.code === 'ArrowLeft') {
      move(-1)
    }
  }

  return (
    <div className="page" onKeyDown={onKeyDown} tabIndex={-1}>
      <div className="page-head">
        <div>
          <h2>🃏 闪卡背诵</h2>
          <p className="muted">从资料的定义句里自动挑出术语做成闪卡；空格键翻面、方向键切换，还能一键导出给 Anki。</p>
        </div>
        <div className="head-actions">
          <a className={`btn${!cards.length ? ' disabled' : ''}`} href={api.flashcardsCsvUrl(docId)} download onClick={(e) => { if (!cards.length) e.preventDefault() }}>
            ⬇️ 导出 Anki CSV
          </a>
          <button className="btn" onClick={shuffle} disabled={cards.length < 2}>🔀 打乱顺序</button>
        </div>
      </div>

      <div className="card fc-toolbar">
        <label>
          <span>选择资料</span>
          <select value={docId} onChange={(e) => { setDocId(e.target.value); load(e.target.value) }} disabled={busy}>
            <option value="">全部资料</option>
            {docs.map((d) => <option key={d.id} value={String(d.id)}>{d.title}（{d.chunk_count} 段）</option>)}
          </select>
        </label>
        <span className="muted small">
          {busy ? '正在整理闪卡…' : cards.length ? `第 ${idx + 1} / ${cards.length} 张 · 来自《${card?.doc_title || '资料'}》` : '还没有闪卡'}
        </span>
      </div>

      {error && <div className="error">{error}</div>}

      {!busy && !cards.length ? (
        <div className="card empty">这份资料里暂时没有识别到“X 是指……”这样的定义句，换一份资料或导出复习提纲试试。</div>
      ) : card ? (
        <>
          <button type="button" className={`flashcard ${back ? 'flipped' : ''}`} onClick={() => setBack((v) => !v)} aria-label={back ? '查看术语' : '查看释义'}>
            <span className="fc-side-label">{back ? '释义' : '术语'} · 点击翻面</span>
            {back ? (
              <span className="fc-back">
                <strong>{card.term}</strong>
                <span>{card.definition}</span>
                <small>{card.sentence}</small>
              </span>
            ) : (
              <span className="fc-term">{card.term}</span>
            )}
          </button>
          <div className="fc-actions">
            <button className="btn" onClick={() => move(-1)}>← 上一张</button>
            <button className="btn primary" onClick={() => setBack((v) => !v)}>{back ? '看术语' : '看释义'}</button>
            <button className="btn" onClick={() => move(1)}>下一张 →</button>
          </div>
          <p className="muted small fc-hint">小提示：先自己回忆释义再翻面，记得更牢；导出的 CSV 带 BOM，Anki 可直接导入为 Front / Back / Tags 三列。</p>
        </>
      ) : (
        <div className="card empty">正在整理闪卡…</div>
      )}
    </div>
  )
}
