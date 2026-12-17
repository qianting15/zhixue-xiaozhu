import { afterEach, describe, expect, it, vi } from 'vitest'
import { api } from '../api.js'

afterEach(() => { vi.restoreAllMocks() })

function mockFetch(status, body) {
  return vi.spyOn(globalThis, 'fetch').mockResolvedValue({
    ok: status >= 200 && status < 300,
    status,
    text: async () => (typeof body === 'string' ? body : JSON.stringify(body)),
  })
}

describe('api 请求封装', () => {
  it('成功时解析 JSON', async () => {
    mockFetch(200, { items: [1, 2] })
    await expect(api.documents()).resolves.toEqual({ items: [1, 2] })
  })

  it('后端返回 detail 时抛出中文错误信息', async () => {
    mockFetch(400, { detail: '资料《笔记》已存在，无需重复上传' })
    await expect(api.importText('笔记', '', '内容')).rejects.toThrow('资料《笔记》已存在，无需重复上传')
  })

  it('无 detail 时回退到带状态码的默认错误', async () => {
    mockFetch(500, 'oops')
    await expect(api.stats()).rejects.toThrow('请求失败（500）')
  })

  it('导出接口失败时抛出导出失败', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue({ ok: false, status: 404 })
    await expect(api.exportOutline(1, 'md')).rejects.toThrow('导出失败（404）')
  })
})
