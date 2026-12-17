import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import KeyModal from '../components/KeyModal.jsx'
import { api } from '../api.js'

vi.mock('../api.js', () => ({
  api: { settings: vi.fn(), saveSettings: vi.fn() },
}))

afterEach(() => { cleanup(); vi.clearAllMocks() })

describe('首次进入的 API Key 引导弹窗', () => {
  it('展示 DeepSeek 开放平台链接，并可跳过', async () => {
    api.settings.mockResolvedValue({ llm_base_url: 'https://api.deepseek.com/v1', llm_model: 'deepseek-chat' })
    const onSkip = vi.fn()
    render(<KeyModal onSkip={onSkip} onDone={vi.fn()} />)
    const link = screen.getByRole('link', { name: /DeepSeek 开放平台/ })
    expect(link).toHaveAttribute('href', 'https://platform.deepseek.com/api_keys')
    expect(link).toHaveAttribute('target', '_blank')
    await waitFor(() => expect(api.settings).toHaveBeenCalled())
    fireEvent.click(screen.getByRole('button', { name: /暂不配置/ }))
    expect(onSkip).toHaveBeenCalledTimes(1)
  })

  it('未填写 Key 时提示错误且不提交', async () => {
    api.settings.mockResolvedValue({ llm_base_url: 'https://api.deepseek.com/v1', llm_model: 'deepseek-chat' })
    render(<KeyModal onSkip={vi.fn()} onDone={vi.fn()} />)
    fireEvent.click(screen.getByRole('button', { name: /保存并启用/ }))
    expect(await screen.findByText(/请先填入 API Key/)).toBeInTheDocument()
    expect(api.saveSettings).not.toHaveBeenCalled()
  })

  it('填写 Key 后保存并回调 onDone', async () => {
    api.settings.mockResolvedValue({ llm_base_url: 'https://api.deepseek.com/v1', llm_model: 'deepseek-chat' })
    api.saveSettings.mockResolvedValue({ configured: true, llm_model: 'deepseek-chat' })
    const onDone = vi.fn()
    const notify = vi.fn()
    render(<KeyModal onSkip={vi.fn()} onDone={onDone} notify={notify} />)
    fireEvent.change(screen.getByPlaceholderText('sk-...'), { target: { value: 'sk-test-123' } })
    fireEvent.click(screen.getByRole('button', { name: /保存并启用/ }))
    await waitFor(() => expect(onDone).toHaveBeenCalledWith({ configured: true, llm_model: 'deepseek-chat' }))
    expect(api.saveSettings).toHaveBeenCalledWith({
      llm_base_url: 'https://api.deepseek.com/v1',
      llm_model: 'deepseek-chat',
      llm_api_key: 'sk-test-123',
    })
    expect(notify).toHaveBeenCalledWith('happy', expect.stringContaining('配置好啦'))
  })
})
