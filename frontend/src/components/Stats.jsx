import React, { useEffect, useState } from 'react'
import { api } from '../api.js'

const COLORS = { correct: '#22a06b', wrong: '#e2534b' }
const BLUE = '#3b82f6'

function stamp() {
  const d = new Date()
  const p = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}`
}

function downloadBlob(blob, filename) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 2000)
}

export default function Stats({ docs, notify }) {
  const [stats, setStats] = useState(null)
  const [docId, setDocId] = useState('')
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')

  async function reload() {
    setError('')
    try {
      setStats(await api.stats())
    } catch (e) {
      setError(e.message)
    }
  }

  useEffect(() => {
    reload()
  }, [])

  const selected = docs.some((d) => String(d.id) === docId) ? docId : docs[0] ? String(docs[0].id) : ''

  async function doExport(format) {
    if (!selected) return
    const doc = docs.find((d) => String(d.id) === selected)
    setBusy(format)
    setError('')
    try {
      const blob = await api.exportOutline(selected, format)
      downloadBlob(blob, `${doc.title}-复习提纲.${format}`)
      notify('happy', format === 'docx' ? '复习提纲已导出为 Word 文档！' : '复习提纲已导出为 Markdown！')
    } catch (e) {
      setError(e.message)
      notify('encourage', '导出失败了，稍后再试试～')
    } finally {
      setBusy('')
    }
  }

  async function exportPdf() {
    setBusy('pdf')
    setError('')
    notify('thinking', '大肥鱼正在排版学习报告…')
    try {
      const blob = await api.reportPdf()
      downloadBlob(blob, `智学小助-学习报告-${stamp()}.pdf`)
      notify('happy', 'PDF 学习报告已导出！')
    } catch (e) {
      setError(e.message)
      notify('oops', 'PDF 学习报告导出失败')
    } finally {
      setBusy('')
    }
  }

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h2>📊 学习报告</h2>
          <p className="muted">看看这段时间的学习成果，导出 PDF 报告，并把课程资料一键整理成复习提纲。</p>
        </div>
        <div className="head-actions">
          <button className="btn primary" onClick={exportPdf} disabled={busy !== ''}>{busy === 'pdf' ? '正在导出…' : '📄 导出 PDF 学习报告'}</button>
          <button className="btn" onClick={reload}>刷新数据</button>
        </div>
      </div>
      {error && <div className="error">{error}</div>}

      {!stats ? (
        <div className="card empty">正在整理学习数据…</div>
      ) : (
        <>
          <section className="stats-grid">
            <Stat label="累计答题" value={stats.attempts} unit="次" />
            <Stat label="答对次数" value={stats.correct} unit="次" />
            <Stat label="正确率" value={stats.attempts ? stats.accuracy : '—'} unit={stats.attempts ? '%' : ''} />
            <Stat label="自测卷" value={stats.quizzes} unit="套" />
            <Stat label="待复习错题" value={stats.wrong_open} unit="题" accent={stats.wrong_open > 0} />
            <Stat label="今日待复习" value={stats.due_wrong || 0} unit="题" accent={(stats.due_wrong || 0) > 0} />
          </section>

          <section className="chart-grid">
            <div className="card chart-card">
              <h3>答题正确率</h3>
              <div className="donut-wrap">
                <Donut
                  percent={stats.attempts ? stats.accuracy : 0}
                  caption={stats.attempts ? `答对 ${stats.correct} / ${stats.attempts}` : '还没有答题记录'}
                />
              </div>
              <div className="legend">
                <span><i style={{ background: BLUE }} />答对</span>
                <span><i style={{ background: '#cfe0f7' }} />答错 / 未答</span>
              </div>
            </div>
            <div className="card chart-card">
              <h3>近 7 天答题趋势</h3>
              <TrendChart trend={stats.trend} />
              <p className="muted small">蓝色为答对、红色为答错；柱顶数字为当天答题次数。</p>
            </div>
          </section>

          <section className="card chart-card report-card">
            <h3>按资料学习情况</h3>
            <DocTable items={stats.by_doc || []} />
          </section>

          <section className="card chart-card report-card">
            <h3>错题知识点分布</h3>
            <TagBars items={stats.wrong_tags} />
          </section>

          <section className="card chart-card report-card">
            <h3>复习提纲导出</h3>
            <p className="muted small">
              自动整理该资料的章节结构、核心概念定义和错题回顾，导出后可直接打印或继续编辑。
            </p>
            {docs.length === 0 ? (
              <div className="small-empty">资料库还是空的，请先到「资料库」上传资料或加载示例资料。</div>
            ) : (
              <div className="export-row">
                <select className="doc-select" value={selected} onChange={(e) => setDocId(e.target.value)}>
                  {docs.map((d) => (
                    <option key={d.id} value={String(d.id)}>
                      {d.title}（{d.filetype.toUpperCase()} · {d.chunk_count} 段）
                    </option>
                  ))}
                </select>
                <button className="btn primary" disabled={busy !== ''} onClick={() => doExport('md')}>
                  {busy === 'md' ? '正在导出…' : '导出 Markdown (.md)'}
                </button>
                <button className="btn" disabled={busy !== ''} onClick={() => doExport('docx')}>
                  {busy === 'docx' ? '正在导出…' : '导出 Word (.docx)'}
                </button>
              </div>
            )}
          </section>
        </>
      )}
    </div>
  )
}

function Stat({ label, value, unit, accent }) {
  return (
    <div className={`card stat ${accent ? 'accent' : ''}`}>
      <div className="stat-label">{label}</div>
      <div className="stat-value">
        {value}
        <span className="stat-unit">{unit}</span>
      </div>
    </div>
  )
}

function DocTable({ items }) {
  const rows = items.filter((d) => d.total > 0)
  if (!rows.length) return <div className="small-empty">还没有按资料统计的答题记录，去「在线自测」做一套题吧。</div>
  return (
    <div className="doc-table">
      {rows.map((d) => {
        const rate = d.total ? Math.round((d.correct / d.total) * 100) : 0
        return (
          <div key={d.document_id} className="doc-row">
            <span className="doc-row-name" title={d.title}>{d.title}</span>
            <div className="doc-row-bar">
              <div className="doc-row-fill" style={{ width: `${rate}%` }} />
            </div>
            <span className="doc-row-num">{d.correct}/{d.total} 题 · {rate}%</span>
          </div>
        )
      })}
    </div>
  )
}

function Donut({ percent, caption }) {
  const r = 54
  const c = 2 * Math.PI * r
  const p = Math.max(0, Math.min(100, percent || 0))
  return (
    <svg viewBox="0 0 140 140" className="donut" role="img" aria-label="答题正确率">
      <circle cx="70" cy="70" r={r} fill="none" stroke="#e3eefc" strokeWidth="14" />
      {p > 0 && (
        <circle
          cx="70" cy="70" r={r} fill="none" stroke={BLUE} strokeWidth="14" strokeLinecap="round"
          strokeDasharray={`${(c * p) / 100} ${c}`} transform="rotate(-90 70 70)"
        />
      )}
      <text x="70" y="68" textAnchor="middle" className="donut-value">{p}%</text>
      <text x="70" y="88" textAnchor="middle" className="donut-caption">{caption}</text>
    </svg>
  )
}

function TrendChart({ trend }) {
  const W = 560
  const H = 210
  const padL = 28
  const padR = 10
  const padT = 16
  const padB = 28
  const max = Math.max(1, ...trend.map((t) => t.total))
  const innerW = W - padL - padR
  const innerH = H - padT - padB
  const slot = innerW / Math.max(1, trend.length)
  const barW = Math.min(26, slot * 0.45)
  const yBase = padT + innerH
  const ticks = [...new Set([0, Math.ceil(max / 2), max])]

  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="trend-svg" role="img" aria-label="近7天答题趋势">
      {ticks.map((v) => {
        const y = yBase - (v / max) * innerH
        return (
          <g key={v}>
            <line x1={padL} x2={W - padR} y1={y} y2={y} stroke="#dbe7f7" strokeDasharray={v === 0 ? '' : '4 4'} />
            <text x={padL - 6} y={y + 4} textAnchor="end" className="axis-text">{v}</text>
          </g>
        )
      })}
      {trend.map((t, i) => {
        const cx = padL + slot * i + slot / 2
        const hTotal = (t.total / max) * innerH
        const hCorrect = (t.correct / max) * innerH
        const hWrong = hTotal - hCorrect
        return (
          <g key={t.date}>
            <title>{`${t.date}：答题 ${t.total} 次，答对 ${t.correct} 次`}</title>
            {t.total === 0 ? (
              <rect x={cx - barW / 2} y={yBase - 2} width={barW} height={2} rx="1" fill="#e3eefc" />
            ) : (
              <>
                {hCorrect > 0 && (
                  <rect x={cx - barW / 2} y={yBase - hCorrect} width={barW} height={hCorrect} rx="3" fill={BLUE} />
                )}
                {hWrong > 0 && (
                  <rect x={cx - barW / 2} y={yBase - hTotal} width={barW} height={hWrong} rx="3" fill={COLORS.wrong} />
                )}
                <text x={cx} y={yBase - hTotal - 4} textAnchor="middle" className="axis-text strong">{t.total}</text>
              </>
            )}
            <text x={cx} y={H - 8} textAnchor="middle" className="axis-text">{t.date.slice(5)}</text>
          </g>
        )
      })}
    </svg>
  )
}

function TagBars({ items }) {
  if (!items.length) return <div className="small-empty">🎉 暂无待复习错题，继续保持！</div>
  const max = Math.max(...items.map((i) => i.count))
  const total = items.reduce((s, i) => s + i.count, 0)
  return (
    <div className="tag-bars">
      {items.map((it) => (
        <div className="tag-bar-row" key={it.tag}>
          <span className="tag-bar-name" title={it.tag}>{it.tag}</span>
          <div className="tag-bar-track">
            <div className="tag-bar-fill" style={{ width: `${Math.max(8, (it.count / max) * 100)}%` }} />
          </div>
          <span className="tag-bar-count">{it.count} 题 · {Math.round((it.count / total) * 100)}%</span>
        </div>
      ))}
    </div>
  )
}
