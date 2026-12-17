import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import LocalModelPanel from '../components/LocalModelPanel.jsx'
import { api } from '../api.js'

vi.mock('../api.js', () => ({ api: { systemInfo: vi.fn() } }))

afterEach(() => { cleanup(); vi.clearAllMocks() })

const SAMPLE = {
  cpu: 'Test CPU 8-Core', cores: 8, ram_gb: 16, gpus: [{ name: 'Test GPU', vram_gb: 8 }], vram_gb: 8,
  gpu_summary: 'Test GPU（显存 8.0 GB）', disk_free_gb: 100, ollama_installed: true,
  ollama_download_url: 'https://ollama.com/download', local_servers: [], advice: '推荐 Test 7B',
  models: [
    { id: 'qwen2.5:7b', name: 'Qwen2.5 7B Instruct', desc: '质量更好', size_gb: 4.7, fit: 'gpu', recommended: true, disk_ok: true, pull_command: 'ollama pull qwen2.5:7b', library_url: 'https://ollama.com/library/qwen2.5' },
    { id: 'qwen2.5:14b', name: 'Qwen2.5 14B Instruct', desc: '太大', size_gb: 9.0, fit: 'heavy', recommended: false, disk_ok: true, pull_command: 'ollama pull qwen2.5:14b', library_url: 'https://ollama.com/library/qwen2.5' },
  ],
}

describe('本地大模型助手', () => {
  it('展示本机配置与推荐模型，并可一键使用', async () => {
    api.systemInfo.mockResolvedValue(SAMPLE)
    const onUse = vi.fn()
    render(<LocalModelPanel onUse={onUse} notify={vi.fn()} />)
    expect(await screen.findByText(/16 GB/)).toBeInTheDocument()
    expect(screen.getByText(/Test CPU 8-Core/)).toBeInTheDocument()
    expect(screen.getByText(/Qwen2.5 7B Instruct/)).toBeInTheDocument()
    expect(screen.getByText(/★ 最适合你的电脑/)).toBeInTheDocument()
    expect(screen.getByText('ollama pull qwen2.5:7b')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /Ollama 官网下载/ })).toHaveAttribute('href', 'https://ollama.com/download')
    fireEvent.click(screen.getByRole('button', { name: '使用此模型' }))
    expect(onUse).toHaveBeenCalledWith('http://127.0.0.1:11434/v1', 'qwen2.5:7b')
  })

  it('检测到正在运行的本地服务时可直接选用已安装模型', async () => {
    api.systemInfo.mockResolvedValue({
      ...SAMPLE,
      local_servers: [{ name: 'Ollama', base_url: 'http://127.0.0.1:11434/v1', models: ['qwen2.5:3b'], running: true }],
    })
    const onUse = vi.fn()
    render(<LocalModelPanel onUse={onUse} notify={vi.fn()} />)
    const btn = await screen.findByRole('button', { name: '使用 qwen2.5:3b' })
    fireEvent.click(btn)
    await waitFor(() => expect(onUse).toHaveBeenCalledWith('http://127.0.0.1:11434/v1', 'qwen2.5:3b'))
  })

  it('探测失败时给出重试入口', async () => {
    api.systemInfo.mockRejectedValue(new Error('boom'))
    render(<LocalModelPanel onUse={vi.fn()} notify={vi.fn()} />)
    expect(await screen.findByText(/检测本机配置失败：boom/)).toBeInTheDocument()
    api.systemInfo.mockResolvedValue(SAMPLE)
    fireEvent.click(screen.getByRole('button', { name: '重试' }))
    expect(await screen.findByText(/16 GB/)).toBeInTheDocument()
  })
})
