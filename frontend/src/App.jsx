import React, { useCallback, useEffect, useRef, useState } from 'react'
import { api } from './api.js'
import Fish from './components/Fish.jsx'
import Home from './components/Home.jsx'
import Docs from './components/Docs.jsx'
import QA from './components/QA.jsx'
import Quiz from './components/Quiz.jsx'
import WrongBook from './components/WrongBook.jsx'
import Settings from './components/Settings.jsx'
import Stats from './components/Stats.jsx'
import Flashcards from './components/Flashcards.jsx'
import KeyModal from './components/KeyModal.jsx'
import DeepSea from './components/DeepSea.jsx'
import BootScreen from './components/BootScreen.jsx'
import EndScreen from './components/EndScreen.jsx'
import { isClickSoundEnabled, playClickSound, setClickSoundEnabled } from './sound.js'

const NAV = [
  { key: 'home', label: '学习台', icon: '🏠' },
  { key: 'docs', label: '资料库', icon: '📚' },
  { key: 'qa', label: '智能问答', icon: '💬' },
  { key: 'quiz', label: '在线自测', icon: '📝' },
  { key: 'wrong', label: '错题本', icon: '🔖' },
  { key: 'cards', label: '闪卡', icon: '🃏' },
  { key: 'stats', label: '学习报告', icon: '📊' },
  { key: 'settings', label: '设置', icon: '⚙️' },
]

const HELLOS = ['鲸鱼娘大肥鱼一直在陪着你哦～', '吐个泡泡，继续加油！', '累了就歇一会儿，大肥鱼在海里等你回来～', '今天也要把错题都消灭掉！']

const KEY_MODAL_DONE = 'zhixue_key_modal_done'
const MASCOT_PREF = 'zhixue_mascot'

export default function App() {
  const [tab, setTab] = useState('home')
  const navRef = useRef(null)
  const [health, setHealth] = useState(null)
  const [stats, setStats] = useState({ documents: 0, chunks: 0, sessions: 0, attempts: 0, accuracy: 0, wrong_open: 0, due_wrong: 0 })
  const [docs, setDocs] = useState([])
  const [offline, setOffline] = useState(false)
  const [fish, setFish] = useState({ mood: 'idle', say: '' })
  const [keyModal, setKeyModal] = useState(false)
  const [docFocus, setDocFocus] = useState(null)
  const [practiceQuiz, setPracticeQuiz] = useState(null)
  const [mascotOn, setMascotOn] = useState(() => {
    try { return localStorage.getItem(MASCOT_PREF) !== 'off' } catch { return true }
  })
  const [soundOn, setSoundOn] = useState(() => isClickSoundEnabled())
  const [booting, setBooting] = useState(() => {
    try { return !window.matchMedia('(prefers-reduced-motion: reduce)').matches } catch { return true }
  })
  const [ending, setEnding] = useState(false)
  const timerRef = useRef(null)

  const notify = useCallback((mood, say, revertMs = 5000) => {
    setFish({ mood, say })
    if (timerRef.current) clearTimeout(timerRef.current)
    timerRef.current = setTimeout(() => setFish({ mood: 'idle', say: '' }), revertMs)
  }, [])

  const refreshDocs = useCallback(async () => {
    const r = await api.documents()
    setDocs(r.items)
    return r.items
  }, [])

  const refreshStats = useCallback(async () => {
    try {
      setStats(await api.stats())
    } catch {
      /* 离线时由 refreshAll 统一处理 */
    }
  }, [])

  const refreshAll = useCallback(async () => {
    try {
      const [h, s, d] = await Promise.all([api.health(), api.stats(), api.documents()])
      setHealth(h)
      setStats(s)
      setDocs(d.items)
      setOffline(false)
    } catch {
      setOffline(true)
    }
  }, [])

  useEffect(() => {
    refreshAll()
    return () => timerRef.current && clearTimeout(timerRef.current)
  }, [refreshAll])

  useEffect(() => {
    // 深色模式偏好需要在首页就生效，不能等设置页挂载
    document.documentElement.dataset.theme = localStorage.getItem('zhixue_theme') === 'dark' ? 'dark' : 'light'
  }, [])

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'auto' })
  }, [tab])

  /* 开机动画：约 2.5 秒后谢幕；系统开启“减弱动效”时直接跳过 */
  useEffect(() => {
    if (!booting) return undefined
    const t = setTimeout(() => setBooting(false), 2500)
    return () => clearTimeout(t)
  }, [booting])

  /* 结束动画：原生窗口关闭前由 desktop.py 调用 window.__zxyClosing() */
  useEffect(() => {
    window.__zxyClosing = () => {
      setEnding(true)
      setTimeout(() => setEnding(false), 1650)
      return true
    }
    return () => { delete window.__zxyClosing }
  }, [])

  /* 顶部导航的液态玻璃胶囊：拖动换页、按压回弹、松手折返（Qyin Liquid Glass） */
  useEffect(() => {
    const glass = window.QyinGlass
    if (!glass || !navRef.current) return undefined
    const handle = glass.tabs(navRef.current, { keyboard: true, accent: '#123c7a' })
    const refresh = () => glass.refresh()
    const timers = [setTimeout(refresh, 120), setTimeout(refresh, 600), setTimeout(refresh, 1500)]
    document.fonts?.ready.then(refresh).catch(() => {})
    window.addEventListener('load', refresh)
    return () => {
      timers.forEach(clearTimeout)
      window.removeEventListener('load', refresh)
      handle.destroy()
    }
  }, [])

  /* 进入界面时优先弹出 API Key 配置引导（本窗口内选择跳过或保存后不再打扰） */
  useEffect(() => {
    if (!health || !health.llm || health.llm.configured) return
    if (keyModal) return
    let done = false
    try { done = sessionStorage.getItem(KEY_MODAL_DONE) === '1' } catch { /* ignore */ }
    if (!done) setKeyModal(true)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [health])

  function closeKeyModal() {
    try { sessionStorage.setItem(KEY_MODAL_DONE, '1') } catch { /* ignore */ }
    setKeyModal(false)
  }

  async function onKeySaved(s) {
    closeKeyModal()
    if (s && s.configured) setHealth((h) => (h ? { ...h, llm: { ...h.llm, configured: true, llm_model: s.llm_model } } : h))
    await refreshAll()
  }

  function toggleMascot(on) {
    setMascotOn(on)
    try { localStorage.setItem(MASCOT_PREF, on ? 'on' : 'off') } catch { /* ignore */ }
    if (!on) notify('idle', '')
  }

  function toggleSound(on) {
    setSoundOn(on)
    setClickSoundEnabled(on)
  }

  function viewSource(documentId, seq) {
    setDocFocus({ documentId, seq, at: Date.now() })
    setTab('docs')
  }

  function startPractice(quiz) {
    setPracticeQuiz(quiz)
    setTab('quiz')
  }

  function pokeFish() {
    playClickSound()
    notify('happy', HELLOS[Math.floor(Math.random() * HELLOS.length)])
  }

  return (
    <div className="app">
      <div className="ocean-bg" aria-hidden="true">
        <div className="anime-sky">
          <span className="anime-rainbow" />
          <span className="anime-cloud c1" />
          <span className="anime-cloud c2" />
          <span className="anime-cloud c3" />
          <span className="anime-cloud c4" />
          <span className="anime-spark s1">✦</span>
          <span className="anime-spark s2">✧</span>
          <span className="anime-spark s3">✦</span>
          <span className="anime-spark s4">✧</span>
          <span className="anime-spark s5">✦</span>
          <span className="anime-spark s6">✧</span>
          <span className="anime-spark s7">✦</span>
          <span className="anime-spark s8">✧</span>
          <span className="anime-shoot sh1" />
          <span className="anime-shoot sh2" />
          <span className="anime-petal p1" />
          <span className="anime-petal p2" />
          <span className="anime-petal p3" />
          <span className="anime-petal p4" />
          <span className="anime-petal p5" />
          <span className="anime-petal p6" />
          <span className="anime-petal p7" />
          <span className="anime-petal p8" />
        </div>
        <DeepSea />
        <span className="ob b1" />
        <span className="ob b2" />
        <span className="ob b3" />
        <span className="ob b4" />
        <span className="ob b5" />
        <svg className="ocean-waves" viewBox="0 0 1440 180" preserveAspectRatio="none">
          <path d="M0,96 C240,150 480,40 720,80 C960,120 1200,40 1440,90 L1440,180 L0,180 Z" fill="rgba(96,165,250,.12)" />
          <path d="M0,126 C260,90 520,160 780,120 C1040,80 1240,140 1440,110 L1440,180 L0,180 Z" fill="rgba(59,130,246,.09)" />
        </svg>
      </div>
      <header className="topbar">
        <div className="brand" onClick={() => setTab('home')}>
          <span className="brand-logo">🐋</span>
          <div>
            <div className="brand-name">鲸音学园</div>
            <div className="brand-sub">AI 课程学习助手 · 鲸鱼娘大肥鱼陪你学</div>
          </div>
        </div>
        <nav className="nav" ref={navRef} role="tablist" aria-label="主导航">
          {NAV.map((n) => (
            <button
              key={n.key}
              role="tab"
              aria-selected={tab === n.key}
              className={tab === n.key ? 'active' : ''}
              onClick={() => setTab(n.key)}
            >
              <span>{n.icon}</span>
              {n.label}
            </button>
          ))}
        </nav>
      </header>

      {offline && (
        <div className="offline">
          ⚠️ 无法连接后端服务，请确认已运行启动脚本（默认地址 http://127.0.0.1:8000）。
          <button className="btn small" onClick={refreshAll}>重试</button>
        </div>
      )}

      <main className="main">
        {tab === 'home' && (
          <Home stats={stats} health={health} docCount={docs.length} onNavigate={setTab} notify={notify} fish={fish} showMascot={mascotOn} />
        )}
        {tab === 'docs' && (
          <Docs
            docs={docs}
            refresh={async () => { await refreshDocs(); await refreshStats() }}
            notify={notify}
            focus={docFocus}
            onFocusDone={() => setDocFocus(null)}
          />
        )}
        {tab === 'qa' && <QA notify={notify} onDataChange={refreshStats} onViewSource={viewSource} />}
        {tab === 'quiz' && (
          <Quiz
            docs={docs}
            notify={notify}
            onDataChange={refreshStats}
            onGoDocs={() => setTab('docs')}
            initialQuiz={practiceQuiz}
            onInitialConsumed={() => setPracticeQuiz(null)}
          />
        )}
        {tab === 'wrong' && <WrongBook notify={notify} onDataChange={refreshStats} onPractice={startPractice} />}
        {tab === 'cards' && <Flashcards docs={docs} notify={notify} />}
        {tab === 'stats' && <Stats docs={docs} notify={notify} />}
        {tab === 'settings' && (
          <Settings
            notify={notify}
            onDataChange={refreshAll}
            mascotOn={mascotOn}
            onToggleMascot={toggleMascot}
            soundOn={soundOn}
            onToggleSound={toggleSound}
          />
        )}
      </main>

      {tab !== 'home' && mascotOn && (
        <button className="fish-float" onClick={pokeFish} title="点一点鲸鱼娘大肥鱼" aria-label="大肥鱼">
          <Fish mood={fish.mood} size={128} say={fish.say} />
        </button>
      )}

      {!booting && keyModal && <KeyModal onDone={onKeySaved} onSkip={closeKeyModal} notify={notify} />}
      {booting && <BootScreen />}
      {ending && <EndScreen />}
    </div>
  )
}
