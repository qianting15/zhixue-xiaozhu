import React, { useEffect, useState } from 'react'
import { api } from '../api.js'

const FIT_LABEL = { gpu: '显卡流畅', cpu: 'CPU 可用', heavy: '配置不足' }

/* 本地大模型助手：探测本机硬件，推荐可下载的模型，并一键填入本地推理服务配置 */
export default function LocalModelPanel({ onUse, notify, currentModel = '' }) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [copied, setCopied] = useState('')

  async function load(refresh = false) {
    setLoading(true)
    setError('')
    try {
      if (!api.systemInfo) throw new Error('当前版本暂不支持硬件探测')
      setData(await api.systemInfo(refresh))
    } catch (e) {
      setError(e.message || '检测失败')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  async function copy(text, key) {
    try {
      await navigator.clipboard.writeText(text)
      setCopied(key)
      setTimeout(() => setCopied(''), 1500)
      notify?.('happy', '命令已复制，粘贴到终端回车即可下载模型')
    } catch {
      notify?.('oops', '复制失败，请手动选中命令复制')
    }
  }

  if (loading && !data) return <div className="local-panel"><p className="muted small">正在检测电脑配置与本地模型服务…</p></div>
  if (error && !data) {
    return (
      <div className="local-panel">
        <div className="error">检测本机配置失败：{error}</div>
        <button className="btn small" type="button" onClick={() => load(true)}>重试</button>
      </div>
    )
  }

  const hw = data
  const usable = (hw.models || []).filter((m) => m.fit !== 'heavy')
  const isQwen = (m) => (m.id.startsWith('qwen2.5') ? 1 : 0)
  const list = [...usable]
    .sort((a, b) => Number(b.recommended) - Number(a.recommended) || isQwen(b) - isQwen(a) || b.size_gb - a.size_gb)
    .slice(0, 5)
  const showList = list.length ? list : (hw.models || []).slice(0, 3)

  return (
    <div className="local-panel">
      <div className="hw-card">
        <div className="hw-head">
          <strong>🖥️ 本机配置</strong>
          <button className="btn small" type="button" onClick={() => load(true)} disabled={loading}>
            {loading ? '检测中…' : '重新检测'}
          </button>
        </div>
        <div className="hw-chips">
          <span title={hw.cpu}>CPU：{hw.cpu}</span>
          <span>内存：{hw.ram_gb} GB</span>
          <span>显卡：{hw.vram_gb ? `${hw.gpus[0]?.name || hw.gpu_summary}（${hw.vram_gb} GB）` : hw.gpu_summary}</span>
          <span>可用磁盘：{hw.disk_free_gb} GB</span>
        </div>
        <p className="hw-advice">{hw.advice}</p>
      </div>

      {hw.local_servers && hw.local_servers.length > 0 ? (
        <div className="local-servers">
          <strong>已检测到本地模型服务</strong>
          {hw.local_servers.map((s) => (
            <div key={s.base_url} className="local-server">
              <span className="tag">{s.name}</span>
              <span className="muted small">{s.base_url}</span>
              {s.models.length ? (
                <div className="server-models">
                  {s.models.map((name) => (
                    <button
                      key={name}
                      type="button"
                      className={`btn small ${currentModel === name ? 'primary' : ''}`}
                      onClick={() => onUse?.(s.base_url, name)}
                    >
                      使用 {name}
                    </button>
                  ))}
                </div>
              ) : (
                <span className="muted small">{s.name} 正在运行，但还没有下载模型，执行下方命令后再点“重新检测”。</span>
              )}
            </div>
          ))}
        </div>
      ) : (
        <p className="muted small">
          未检测到正在运行的本地大模型服务（Ollama / LM Studio）。
          {hw.ollama_installed ? ' 已检测到你安装了 Ollama，启动它后点“重新检测”即可直接使用。' : ' 按下面三步安装后即可离线使用。'}
        </p>
      )}

      <div className="model-list">
        <strong>根据你的配置推荐的模型</strong>
        {showList.map((m) => (
          <div key={m.id} className={`model-item ${m.recommended ? 'recommended' : ''}`}>
            <div className="model-main">
              <div className="model-title">
                <b>{m.name}</b>
                {m.recommended && <span className="tag strong">★ 最适合你的电脑</span>}
                <span className={`tag fit-${m.fit}`}>{FIT_LABEL[m.fit]}</span>
                {!m.disk_ok && <span className="tag fit-heavy">磁盘空间不足</span>}
              </div>
              <p className="muted small">{m.desc} 约 {m.size_gb} GB。</p>
              <div className="model-cmd">
                <code>{m.pull_command}</code>
                <button className="btn small" type="button" onClick={() => copy(m.pull_command, m.id)}>
                  {copied === m.id ? '已复制 ✓' : '复制命令'}
                </button>
                <button
                  className="btn small primary"
                  type="button"
                  onClick={() => onUse?.('http://127.0.0.1:11434/v1', m.id)}
                  disabled={!m.disk_ok}
                >
                  使用此模型
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>

      <div className="local-steps muted small">
        <p>
          部署步骤：① 前往{' '}
          <a href={hw.ollama_download_url || 'https://ollama.com/download'} target="_blank" rel="noreferrer">Ollama 官网下载 ↗</a>
          {' '}安装并启动；② 打开终端（PowerShell / CMD）执行上面复制的 <code>ollama pull</code> 命令下载模型（首次需联网，之后完全离线）；
          ③ 回到这里点击“使用此模型”，保存后即可离线问答与出题。
        </p>
        <p>接口地址统一填 <code>http://127.0.0.1:11434/v1</code>，本地模型不需要 API Key；模型下载后也可用 LM Studio、vLLM 等任意 OpenAI 兼容服务。</p>
      </div>
    </div>
  )
}
