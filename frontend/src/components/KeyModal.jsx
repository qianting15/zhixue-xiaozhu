import React, { useEffect, useRef, useState } from 'react'
import { api } from '../api.js'
import LocalModelPanel from './LocalModelPanel.jsx'

const DEEPSEEK_KEYS_URL = 'https://platform.deepseek.com/api_keys'
const LOCAL_URL_RE = /^https?:\/\/(localhost|127\.|0\.0\.0\.0|\[::1\]|host\.docker\.internal)/i

/* 首次进入时的大模型引导弹窗：可配置云端 API Key，也可改用本地部署的大模型，或跳过继续使用本地降级模式 */
export default function KeyModal({ onDone, onSkip, notify }) {
  const [mode, setMode] = useState('cloud')
  const [baseUrl, setBaseUrl] = useState('https://api.deepseek.com/v1')
  const [model, setModel] = useState('deepseek-chat')
  const [apiKey, setApiKey] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const tabsRef = useRef(null)

  useEffect(() => {
    api.settings().then((s) => {
      if (s.llm_base_url) setBaseUrl(s.llm_base_url)
      if (s.llm_model) setModel(s.llm_model)
      if (s.is_local) setMode('local')
    }).catch(() => { /* 离线时使用默认地址 */ })
  }, [])

  useEffect(() => {
    const glass = window.QyinGlass
    if (!glass || !tabsRef.current) return undefined
    const handle = glass.tabs(tabsRef.current, { keyboard: true, accent: '#ffffff' })
    return () => handle.destroy()
  }, [])

  function switchMode(next) {
    setMode(next)
    setError('')
    if (next === 'cloud' && LOCAL_URL_RE.test(baseUrl)) {
      setBaseUrl('https://api.deepseek.com/v1')
      setModel('deepseek-chat')
    }
    if (next === 'local' && !LOCAL_URL_RE.test(baseUrl)) {
      setBaseUrl('http://127.0.0.1:11434/v1')
      setModel('qwen2.5:3b')
    }
  }

  function useLocalModel(url, name) {
    setBaseUrl(url)
    setModel(name)
    setError('')
    notify?.('happy', `已填入本地模型 ${name}，保存后即可离线使用`)
  }

  async function save() {
    if (mode === 'cloud') {
      if (!apiKey.trim()) return setError('请先填入 API Key，或者选择“暂不配置”')
    } else {
      if (!LOCAL_URL_RE.test(baseUrl.trim())) return setError('本地模型请填写以 http://127.0.0.1 开头的本地接口地址（如 http://127.0.0.1:11434/v1）')
      if (!model.trim()) return setError('请先选择或填写本地模型名称')
    }
    setBusy(true)
    setError('')
    try {
      const body = mode === 'cloud'
        ? { llm_base_url: baseUrl, llm_model: model, llm_api_key: apiKey.trim() }
        : { llm_base_url: baseUrl.trim(), llm_model: model.trim(), llm_api_key: apiKey.trim() || undefined }
      const s = await api.saveSettings(body)
      notify?.('happy', mode === 'local' ? '本地大模型配置好啦，快试试离线问答和出题吧！' : '大模型配置好啦，快试试问答和出题吧！')
      onDone?.(s)
    } catch (e) {
      setError(`保存失败：${e.message}`)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="modal-mask" role="dialog" aria-modal="true" aria-label="配置大模型">
      <div className="card key-modal">
        <div className="key-modal-head">
          <img src="/mascot-fallback.png" alt="鲸鱼娘大肥鱼" />
          <div>
            <h3>先配置一下大模型吧</h3>
            <p className="muted small">可以用云端 API Key，也可以本地部署免费大模型；都不配置也能使用本地检索与模板出题。</p>
          </div>
        </div>

        <div className="key-tabs" ref={tabsRef} role="tablist">
          <button type="button" role="tab" aria-selected={mode === 'cloud'} className={mode === 'cloud' ? 'active' : ''} onClick={() => switchMode('cloud')}>
            ☁️ 云端 API Key
          </button>
          <button type="button" role="tab" aria-selected={mode === 'local'} className={mode === 'local' ? 'active' : ''} onClick={() => switchMode('local')}>
            💻 本地大模型（免费离线）
          </button>
        </div>

        {mode === 'cloud' ? (
          <>
            <label>
              API Key
              <input
                type="password"
                value={apiKey}
                autoFocus
                autoComplete="off"
                placeholder="sk-..."
                onChange={(e) => setApiKey(e.target.value)}
                onKeyDown={(e) => { if (e.key === 'Enter') save() }}
              />
              <span className="hint">密钥只保存在本机 SQLite 数据库中，不会上传到其他地方。</span>
            </label>
            <label>
              接口地址（OpenAI 兼容）
              <input value={baseUrl} onChange={(e) => setBaseUrl(e.target.value)} />
            </label>
            <label>
              模型名称
              <input value={model} onChange={(e) => setModel(e.target.value)} />
            </label>
            <div className="key-links">
              <a href={DEEPSEEK_KEYS_URL} target="_blank" rel="noreferrer">还没有 Key？前往 DeepSeek 开放平台获取 ↗</a>
            </div>
          </>
        ) : (
          <>
            <LocalModelPanel onUse={useLocalModel} notify={notify} currentModel={model} />
            <div className="key-form-grid">
              <label>
                本地接口地址（OpenAI 兼容）
                <input value={baseUrl} onChange={(e) => setBaseUrl(e.target.value)} placeholder="http://127.0.0.1:11434/v1" />
              </label>
              <label>
                本地模型名称
                <input value={model} onChange={(e) => setModel(e.target.value)} placeholder="qwen2.5:3b" />
              </label>
            </div>
            <label>
              API Key（本地模型可留空）
              <input
                type="password"
                value={apiKey}
                autoComplete="off"
                placeholder="本地模型无需填写"
                onChange={(e) => setApiKey(e.target.value)}
              />
            </label>
          </>
        )}

        {error && <div className="error">{error}</div>}

        <div className="modal-actions">
          <button className="btn" type="button" onClick={onSkip} disabled={busy}>暂不配置，先跳过</button>
          <button className="btn primary" type="button" onClick={save} disabled={busy}>
            {busy ? '正在保存…' : mode === 'local' ? '保存并启用本地模型' : '保存并启用'}
          </button>
        </div>
      </div>
    </div>
  )
}
