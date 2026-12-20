import React, { useEffect, useRef, useState } from 'react'
import { api } from '../api.js'
import LocalModelPanel from './LocalModelPanel.jsx'

const DEEPSEEK_KEYS_URL = 'https://platform.deepseek.com/api_keys'

function stamp() {
  const d = new Date()
  const p = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}-${p(d.getHours())}${p(d.getMinutes())}`
}

export default function Settings({ notify, onDataChange, mascotOn = true, onToggleMascot, soundOn = true, onToggleSound }) {
  const mascotRef = useRef(null)
  const mascotGlassRef = useRef(null)
  const soundRef = useRef(null)
  const soundGlassRef = useRef(null)
  const themeRef = useRef(null)
  const themeGlassRef = useRef(null)
  const [theme, setTheme] = useState(() => (localStorage.getItem('zhixue_theme') === 'dark' ? 'dark' : 'light'))
  const [info, setInfo] = useState(null)
  const [baseUrl, setBaseUrl] = useState('')
  const [model, setModel] = useState('')
  const [apiKey, setApiKey] = useState('')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [dataBusy, setDataBusy] = useState('')
  const [showLocal, setShowLocal] = useState(false)

  useEffect(() => {
    const glass = window.QyinGlass
    if (!glass) return undefined
    const handles = []
    if (mascotRef.current) {
      mascotGlassRef.current = glass.switch(mascotRef.current, { reflection: 'soft' })
      handles.push(mascotGlassRef.current)
    }
    if (soundRef.current) {
      soundGlassRef.current = glass.switch(soundRef.current, { reflection: 'soft' })
      handles.push(soundGlassRef.current)
    }
    if (themeRef.current) {
      themeGlassRef.current = glass.switch(themeRef.current, { reflection: 'soft' })
      handles.push(themeGlassRef.current)
    }
    return () => {
      handles.forEach((h) => h.destroy())
      mascotGlassRef.current = null
      soundGlassRef.current = null
      themeGlassRef.current = null
    }
  }, [])

  useEffect(() => {
    mascotGlassRef.current?.sync()
    soundGlassRef.current?.sync()
    themeGlassRef.current?.sync()
  }, [mascotOn, soundOn, theme])

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    localStorage.setItem('zhixue_theme', theme)
  }, [theme])

  function useLocalModel(url, name) {
    setBaseUrl(url)
    setModel(name)
    setMessage(`已填入本地模型 ${name}，点击“保存设置”后生效（本地模型无需 API Key）`)
    notify?.('happy', `已填入本地模型 ${name}`)
  }

  async function load() {
    try {
      const s = await api.settings()
      setInfo(s)
      setBaseUrl(s.llm_base_url)
      setModel(s.llm_model)
    } catch (e) {
      setMessage(e.message)
    }
  }

  useEffect(() => {
    load()
  }, [])

  async function save(e) {
    e.preventDefault()
    setBusy(true)
    setMessage('')
    try {
      const s = await api.saveSettings({ llm_base_url: baseUrl, llm_model: model, llm_api_key: apiKey })
      setInfo(s)
      setApiKey('')
      setMessage('✅ 设置已保存')
      onDataChange?.()
      notify(s.configured ? 'happy' : 'idle', s.configured ? '大模型配置好啦，快试试问答！' : '设置已保存')
    } catch (err) {
      setMessage(`保存失败：${err.message}`)
    } finally {
      setBusy(false)
    }
  }

  async function test() {
    setBusy(true)
    setMessage('')
    notify('thinking', '大肥鱼正在敲大模型的门…')
    try {
      const r = await api.testSettings()
      if (r.ok) {
        setMessage(`✅ 连接成功，模型回复：${r.reply}`)
        notify('happy', '大模型连接成功！')
      } else {
        setMessage(`❌ 连接失败：${r.error}`)
        notify('oops', '大模型连接失败')
      }
    } catch (err) {
      setMessage(`测试失败：${err.message}`)
    } finally {
      setBusy(false)
    }
  }

  async function backupDb() {
    setDataBusy('backup')
    try {
      const blob = await api.backup()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `zhixue-backup-${stamp()}.db`
      document.body.appendChild(a)
      a.click()
      a.remove()
      setTimeout(() => URL.revokeObjectURL(url), 2000)
      notify('happy', '数据库备份已导出，请妥善保存！')
    } catch (e) {
      notify('oops', `备份失败：${e.message}`)
    } finally {
      setDataBusy('')
    }
  }

  async function clearAll() {
    if (!window.confirm('确定清空全部学习数据吗？所有资料、问答记录、自测卷、错题本和答题记录都会被删除（大模型设置保留），且无法恢复。建议先导出备份。')) return
    setDataBusy('clear')
    try {
      await api.clearData()
      notify('idle', '学习数据已清空')
      await onDataChange?.()
    } catch (e) {
      notify('oops', `清空失败：${e.message}`)
    } finally {
      setDataBusy('')
    }
  }

  return (
    <div className="page narrow">
      <div className="page-head">
        <div>
          <h2>⚙️ 设置</h2>
          <p className="muted">配置大模型后，问答与出题会调用大模型；不配置也能用本地检索与模板出题。</p>
        </div>
      </div>

      <form className="card settings-form" onSubmit={save}>
        <div className={`mode-banner ${info?.configured ? 'ok' : 'warn'}`}>
          {info?.configured
            ? (info.is_local
              ? `当前状态：本地大模型（${info.llm_model}，无需 API Key）`
              : `当前状态：已配置大模型（${info.llm_model}，密钥 ${info.key_hint}）`)
            : '当前状态：未配置大模型，正在使用本地降级模式'}
        </div>

        <label>
          接口地址（OpenAI 兼容 /chat/completions）
          <input value={baseUrl} onChange={(e) => setBaseUrl(e.target.value)} placeholder="https://api.deepseek.com/v1" />
          <span className="hint">DeepSeek 填 https://api.deepseek.com/v1；通义千问兼容模式填 https://dashscope.aliyuncs.com/compatible-mode/v1；本地 Ollama 填 http://127.0.0.1:11434/v1</span>
        </label>

        <label>
          模型名称
          <input value={model} onChange={(e) => setModel(e.target.value)} placeholder="deepseek-chat" />
        </label>

        <label>
          API Key
          <input type="password" value={apiKey} onChange={(e) => setApiKey(e.target.value)}
                 placeholder={info?.has_key ? `已保存（${info.key_hint}），留空则不修改` : 'sk-...'} autoComplete="off" />
          <span className="hint">
            密钥只保存在本机 SQLite 数据库中，不会上传到任何其他地方；也可以改用环境变量 DEEPSEEK_API_KEY；使用本地模型时 API Key 可留空。
            <a href={DEEPSEEK_KEYS_URL} target="_blank" rel="noreferrer"> 前往 DeepSeek 开放平台获取 Key ↗</a>
          </span>
        </label>

        {message && <div className="settings-msg">{message}</div>}

        <div className="form-actions">
          <button className="btn primary" type="submit" disabled={busy}>{busy ? '请稍候…' : '保存设置'}</button>
          <button className="btn" type="button" onClick={test} disabled={busy || !info?.configured}>测试连接</button>
        </div>
      </form>

      <div className="card settings-form">
        <h3>💻 本地大模型部署助手</h3>
        <p className="muted small">不想用在线 API Key？可以检测这台电脑的 CPU / 内存 / 显卡，推荐能流畅运行的本地模型，并一键填入 Ollama 等本地推理服务的配置。</p>
        <div className="form-actions">
          <button className="btn" type="button" onClick={() => setShowLocal((v) => !v)}>
            {showLocal ? '收起本地模型助手' : '检测本机配置并推荐模型'}
          </button>
        </div>
        {showLocal && <LocalModelPanel onUse={useLocalModel} notify={notify} currentModel={model} />}
      </div>

      <div className="card settings-form">
        <h3>🐋 吉祥物</h3>
        <label className="toggle">
          <input ref={mascotRef} type="checkbox" checked={mascotOn} onChange={(e) => onToggleMascot?.(e.target.checked)} />
          <span>显示鲸鱼娘吉祥物（首页立绘与右下角悬浮形象）</span>
        </label>
        <p className="hint">关闭后只隐藏演示用的 Live2D 形象，不影响任何学习功能；下次打开仍会记住你的选择。</p>
        <label className="toggle">
          <input ref={soundRef} type="checkbox" checked={soundOn} onChange={(e) => onToggleSound?.(e.target.checked)} />
          <span>点击音效（点一下鲸鱼娘播一声同款叫声）</span>
        </label>
        <p className="hint">与 DSHpet 相同的点击音效：音量 0.5，100ms 内连续点击只响一次；关掉即完全静音，下次打开仍会记住你的选择。</p>
      </div>

      <div className="card settings-form">
        <h3>🎨 外观</h3>
        <label className="toggle theme-toggle">
          <input ref={themeRef} type="checkbox" checked={theme === 'dark'} onChange={(e) => setTheme(e.target.checked ? 'dark' : 'light')} />
          <span>深色模式（深海夜潜主题）</span>
        </label>
        <p className="hint">深色模式会把页面、卡片和输入框切换为夜晚深海的暗色玻璃材质；下次打开仍会记住你的选择。</p>
      </div>

      <div className="card settings-form">
        <h3>🗂️ 数据管理</h3>
        <p className="muted small">所有资料、题库和答题记录都保存在本机 SQLite 数据库中。建议在清理数据或重装前先导出备份。</p>
        <div className="data-actions">
          <button className="btn" type="button" onClick={backupDb} disabled={dataBusy !== ''}>{dataBusy === 'backup' ? '正在导出…' : '导出数据库备份 (.db)'}</button>
          <button className="btn danger" type="button" onClick={clearAll} disabled={dataBusy !== ''}>{dataBusy === 'clear' ? '正在清空…' : '清空全部学习数据'}</button>
        </div>
      </div>

      <div className="card fish-intro">
        <h3>🐋 虚拟形象与致谢</h3>
        <p className="credit">
          大肥鱼（鲸鱼娘）Live2D 模型：B站@氵六青（绑定/动作/表情）；角色形象原作：上善无形「溟月」，女仆鲸鱼娘二设：ZipZipPipe；
          经开源项目 Andersen216/dsh-whale-girl-live2d 采用（代码 MIT，模型素材 CC BY-NC-SA 4.0，仅非商业使用）。
          点击音效：PC2005-cloud/dsh-pet（MIT），click-duck.wav 原样使用。
          运行时：Live2D Cubism Core（Live2D Inc.）、PIXI.js 6.5.10（MIT）、pixi-live2d-display 0.4.0（MIT）。
        </p>
      </div>
    </div>
  )
}
