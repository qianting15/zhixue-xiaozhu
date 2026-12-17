import React, { useEffect, useState } from 'react'
import { api } from '../api.js'

const DEEPSEEK_KEYS_URL = 'https://platform.deepseek.com/api_keys'

/* 首次进入时的 API Key 引导弹窗：可立即配置，也可跳过继续使用本地降级模式 */
export default function KeyModal({ onDone, onSkip, notify }) {
  const [baseUrl, setBaseUrl] = useState('https://api.deepseek.com/v1')
  const [model, setModel] = useState('deepseek-chat')
  const [apiKey, setApiKey] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    api.settings().then((s) => {
      if (s.llm_base_url) setBaseUrl(s.llm_base_url)
      if (s.llm_model) setModel(s.llm_model)
    }).catch(() => { /* 离线时使用默认地址 */ })
  }, [])

  async function save() {
    if (!apiKey.trim()) return setError('请先填入 API Key，或者选择“暂不配置”')
    setBusy(true)
    setError('')
    try {
      const s = await api.saveSettings({ llm_base_url: baseUrl, llm_model: model, llm_api_key: apiKey.trim() })
      notify?.('happy', '大模型配置好啦，快试试问答和出题吧！')
      onDone?.(s)
    } catch (e) {
      setError(`保存失败：${e.message}`)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="modal-mask" role="dialog" aria-modal="true" aria-label="配置大模型 API Key">
      <div className="card key-modal">
        <div className="key-modal-head">
          <img src="/mascot-fallback.png" alt="鲸鱼娘大肥鱼" />
          <div>
            <h3>先配置一下大模型 API Key 吧</h3>
            <p className="muted small">配置后问答与出题由大模型生成，效果更好；不配置也能使用本地检索与模板出题。</p>
          </div>
        </div>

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
        {error && <div className="error">{error}</div>}

        <div className="modal-actions">
          <button className="btn" type="button" onClick={onSkip} disabled={busy}>暂不配置，先跳过</button>
          <button className="btn primary" type="button" onClick={save} disabled={busy}>{busy ? '正在保存…' : '保存并启用'}</button>
        </div>
      </div>
    </div>
  )
}
