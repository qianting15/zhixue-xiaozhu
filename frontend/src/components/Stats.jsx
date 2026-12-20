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
  const [goalInput, setGoalInput] = useState('')

  async function reload() {
    setError('')
    try {
      const data = await api.stats()
      setStats(data)
      setGoalInput((v) => (v === '' ? String(data.daily_goal ?? 20) : v))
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
      downloadBlob(blob, `鲸音学园-学习报告-${stamp()}.pdf`)
      notify('happy', 'PDF 学习报告已导出！')
    } catch (e) {
      setError(e.message)
      notify('oops', 'PDF 学习报告导出失败')
    } finally {
      setBusy('')
    }
  }

  async function saveGoal() {
    const goal = Number(goalInput)
    if (!Number.isInteger(goal) || goal < 1 || goal > 200) {
      notify('oops', '每日目标请填 1 到 200 之间的整数哦')
      return
    }
    setError('')
    try {
      await api.saveDailyGoal(goal)
      notify('happy', `每日目标已设为 ${goal} 题，加油！`)
      await reload()
    } catch (e) {
      setError(e.message)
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

          <section className="card chart-card report-card goal-card">
            <div className="goal-head">
              <h3>每日目标</h3>
              <span className="muted small">
                今日已答 {stats.today_attempts ?? 0} / {stats.daily_goal ?? 20} 题 · 已连续学习 {stats.streak_days ?? 0} 天
              </span>
            </div>
            <div className="goal-row">
              <div className="goal-bar" role="progressbar" aria-valuemin="0" aria-valuemax={stats.daily_goal ?? 20} aria-valuenow={Math.min(stats.today_attempts ?? 0, stats.daily_goal ?? 20)}>
                <div className="goal-bar-fill" style={{ width: `${Math.min(100, ((stats.today_attempts ?? 0) / Math.max(1, stats.daily_goal ?? 20)) * 100)}%` }} />
              </div>
              <input className="goal-input" type="number" min="1" max="200" value={goalInput} onChange={(e) => setGoalInput(e.target.value)} aria-label="每日答题目标" />
              <button className="btn small" onClick={saveGoal}>保存目标</button>
            </div>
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
            <h3>学习日历 · 近 12 周</h3>
            <Heatmap data={stats.heatmap || []} />
            <p className="muted small">颜色越深代表当天答题越多、正确率越高；悬停方格可查看日期与题数。</p>
          </section>

          <section className="card chart-card report-card">
            <h3>知识点掌握雷达</h3>
            <RadarChart items={(stats.tag_accuracy || []).filter((i) => i.total > 0)} />
            <p className="muted small">越靠近外圈说明该知识点正确率越高；建议优先复习靠内、题数较多的知识点。</p>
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

function Heatmap({ data }) {
  if (!data || !data.length) return <div className="small-empty">还没有学习日历数据，做几道题就会点亮格子啦。</div>
  const max = Math.max(1, ...data.map((d) => d.total))
  const weeks = Math.ceil(data.length / 7)
  return (
    <div className="heatmap" style={{ gridTemplateColumns: `repeat(${weeks}, minmax(0, 1fr))` }} role="img" aria-label="近 12 周学习日历热力图">
      {data.map((d) => {
        const level = d.total === 0 ? 0 : Math.min(4, Math.ceil((d.total / max) * 4))
        const title = `${d.date}：答题 ${d.total} 次，答对 ${d.correct} 次`
        return <div key={d.date} className={`heat-cell lvl-${level}`} title={title}><span className="sr-only">{title}</span></div>
      })}
    </div>
  )
}

function RadarChart({ items }) {
  if (!items || !items.length) return <div className="small-empty">还没有知识点答题记录，去「在线自测」做一套题吧。</div>
  const rows = items.slice(0, 6)
  if (rows.length < 3) {
    return (
      <div className="radar-fallback">
        <p className="muted small">答题涉及的知识点还不够 3 个，先用条形看一下当前掌握情况：</p>
        {rows.map((it) => (
          <div className="tag-bar-row" key={it.tag}>
            <span className="tag-bar-name">{it.tag}</span>
            <div className="tag-bar-track"><div className="tag-bar-fill" style={{ width: `${Math.round(it.accuracy)}%` }} /></div>
            <span className="tag-bar-count">{it.correct}/{it.total} 题 · {Math.round(it.accuracy)}%</span>
          </div>
        ))}
      </div>
    )
  }
  const W = 340
  const H = 250
  const cx = W / 2
  const cy = 122
  const R = 78
  const n = rows.length
  const angle = (i) => -Math.PI / 2 + (i * 2 * Math.PI) / n
  const point = (i, frac) => [cx + Math.cos(angle(i)) * R * frac, cy + Math.sin(angle(i)) * R * frac]
  const ringPoints = (frac) => rows.map((_, i) => point(i, frac).map((v) => v.toFixed(1)).join(',')).join(' ')
  const dataPoints = rows.map((it, i) => point(i, Math.max(0.06, Math.max(0, Math.min(100, it.accuracy)) / 100)))
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="radar-svg" role="img" aria-label="知识点掌握雷达图">
      {[0.25, 0.5, 0.75, 1].map((f) => (
        <polygon key={f} points={ringPoints(f)} fill="none" stroke="#cfe2fb" strokeWidth="1" />
      ))}
      {rows.map((_, i) => {
        const [x, y] = point(i, 1)
        return <line key={i} x1={cx} y1={cy} x2={x} y2={y} stroke="#d9e8fb" strokeWidth="1" />
      })}
      <polygon points={dataPoints.map((p) => p.map((v) => v.toFixed(1)).join(',')).join(' ')} fill="rgba(59,130,246,.28)" stroke={BLUE} strokeWidth="2.5" strokeLinejoin="round" />
      {dataPoints.map(([x, y], i) => <circle key={i} cx={x} cy={y} r="4" fill="#fff" stroke={BLUE} strokeWidth="2" />)}
      {rows.map((it, i) => {
        const [x, y] = point(i, 1.24)
        const cos = Math.cos(angle(i))
        const anchor = cos > 0.35 ? 'start' : cos < -0.35 ? 'end' : 'middle'
        return (
          <g key={it.tag}>
            <text x={x} y={y + 4} textAnchor={anchor} className="radar-label">{it.tag}</text>
            <text x={x} y={y + 18} textAnchor={anchor} className="radar-value">{Math.round(it.accuracy)}%</text>
          </g>
        )
      })}
    </svg>
  )
}
