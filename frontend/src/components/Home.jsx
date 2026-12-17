import React from 'react'
import Fish from './Fish.jsx'

const FEATURES = [
  { key: 'docs', icon: '📚', title: '资料库', desc: '上传 PDF / Word / PPT / TXT / Markdown 课程资料，自动按标题切块并建立检索索引。' },
  { key: 'qa', icon: '💬', title: '智能问答', desc: '基于你的资料回答问题并标注出处，引用可一键跳转到原文片段；配置大模型后还能自动改写问题。' },
  { key: 'quiz', icon: '📝', title: '在线自测', desc: '按资料生成选择题与简答题（无 Key 也能出选择题），错题自动收入错题本。' },
  { key: 'wrong', icon: '🔖', title: '错题本', desc: '连续答对 2 次才移出，按 1/3/7 天间隔提醒复习，支持只练错题与按知识点专项练习。' },
  { key: 'stats', icon: '📊', title: '学习报告', desc: '正确率、近 7 天趋势、按资料统计与错题知识点分布，一键导出复习提纲或 PDF 报告。' },
]

export default function Home({ stats, health, onNavigate, notify, docCount, fish, showMascot = true }) {
  const configured = health?.llm?.configured
  return (
    <div className="home">
      <section className={`hero card ${showMascot ? '' : 'hero-solo'}`}>
        <div className="hero-text">
          <span className="badge">AI 智能体综合应用设计</span>
          <h1>智学小助</h1>
          <p className="sub">把课程资料交给它，让 AI 帮你划重点、答疑、出题、整理错题。</p>
          <div className="hero-actions">
            <button className="btn primary" onClick={() => onNavigate('docs')}>上传资料</button>
            <button className="btn" onClick={() => onNavigate('qa')}>开始提问</button>
            <button className="btn" onClick={() => onNavigate('quiz')}>生成自测</button>
          </div>
          <p className={`mode-tip ${configured ? 'ok' : 'warn'}`}>
            {configured
              ? `大模型已连接：${health.llm.llm_model}`
              : '当前未配置大模型密钥，问答与出题将使用本地检索降级模式（配置后效果更佳）。'}
          </p>
        </div>
        {showMascot && (
          <div className="hero-fish">
            <Fish
              mood={fish ? fish.mood : 'idle'}
              size={230}
              priority={2}
              say={(fish && fish.say) || '你好，我是鲸鱼娘大肥鱼！今天也要加油学习哦～'}
              onClick={() => notify && notify('happy', '你好呀，我是鲸鱼娘大肥鱼，有什么想复习的都可以问我～')}
            />
          </div>
        )}
      </section>

      {stats.due_wrong > 0 && (
        <button className="card due-banner" onClick={() => onNavigate('wrong')}>
          <span className="due-icon">⏰</span>
          <span className="due-text">
            今天有 <b>{stats.due_wrong}</b> 道错题到复习时间啦，趁热打铁去复习一下吧！
          </span>
          <span className="feature-go">去复习 →</span>
        </button>
      )}

      <section className="stats-grid">
        <Stat label="学习资料" value={docCount} unit="份" />
        <Stat label="知识片段" value={stats.chunks} unit="段" />
        <Stat label="累计答题" value={stats.attempts} unit="次" />
        <Stat label="正确率" value={stats.accuracy == null ? '—' : stats.accuracy} unit={stats.accuracy == null ? '' : '%'} />
        <Stat label="待复习错题" value={stats.wrong_open} unit="题" accent={stats.wrong_open > 0} />
      </section>

      <section className="feature-grid">
        {FEATURES.map((f) => (
          <button key={f.key} className="card feature" onClick={() => onNavigate(f.key)}>
            <div className="feature-icon">{f.icon}</div>
            <h3>{f.title}</h3>
            <p>{f.desc}</p>
            <span className="feature-go">进入 →</span>
          </button>
        ))}
      </section>

      <section className="card fish-intro">
        <h3>🐋 学习伙伴：鲸鱼娘 · 大肥鱼</h3>
        <p>
          大肥鱼是智学小助的虚拟形象——一位蓝色长发、戴着女仆头饰、身后拖着大鲸尾的鲸鱼娘，采用 Live2D 技术实时渲染，会眨眼、呼吸、轻轻摆动；
          说话时嘴巴会跟着张合，待机时偶尔吐个泡泡；在你思考时冒出问号、在你答对时开心欢笑、在你答错时流汗鼓励。点击鲸鱼娘可以随时和她打招呼。
        </p>
        <p className="credit">
          模型致谢：鲸鱼娘角色「上善无形（溟月）→ ZipZipPipe → B站@氵六青」Live2D 模型，经 Andersen216/dsh-whale-girl-live2d 采用，CC BY-NC-SA 4.0（非商业使用）。
        </p>
      </section>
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
