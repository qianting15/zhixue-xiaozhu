import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import Home from '../components/Home.jsx'

vi.mock('../components/Fish.jsx', () => ({ default: () => <div data-testid="fish" /> }))

const stats = { documents: 1, chunks: 2, sessions: 0, attempts: 5, accuracy: 60, wrong_open: 2, due_wrong: 2 }

afterEach(() => { cleanup(); vi.clearAllMocks() })

describe('学习台首页', () => {
  it('有待复习错题时显示提醒横幅并可跳转错题本', () => {
    const onNavigate = vi.fn()
    render(<Home stats={stats} health={{ llm: { configured: false } }} docCount={1} onNavigate={onNavigate} fish={{ mood: 'idle', say: '' }} />)
    const banner = screen.getByRole('button', { name: /今天有/ })
    expect(banner).toHaveTextContent('2 道错题到复习时间')
    fireEvent.click(banner)
    expect(onNavigate).toHaveBeenCalledWith('wrong')
  })

  it('没有到期错题时不显示复习提醒', () => {
    render(<Home stats={{ ...stats, due_wrong: 0 }} health={{ llm: { configured: false } }} docCount={1} onNavigate={vi.fn()} fish={{ mood: 'idle', say: '' }} />)
    expect(screen.queryByRole('button', { name: /今天有/ })).toBeNull()
  })

  it('关闭吉祥物开关后不渲染首页立绘，但功能卡仍为 5 张', () => {
    render(<Home stats={stats} health={{ llm: { configured: false } }} docCount={1} onNavigate={vi.fn()} fish={{ mood: 'idle', say: '' }} showMascot={false} />)
    expect(screen.queryByTestId('fish')).toBeNull()
    expect(document.querySelectorAll('.feature')).toHaveLength(5)
  })

  it('未配置大模型时展示降级提示', () => {
    render(<Home stats={stats} health={{ llm: { configured: false } }} docCount={1} onNavigate={vi.fn()} fish={{ mood: 'idle', say: '' }} />)
    expect(screen.getByText(/本地检索降级模式/)).toBeInTheDocument()
  })
})
