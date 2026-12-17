const BASE = ''

async function request(path, options = {}) {
  const res = await fetch(BASE + path, options)
  const text = await res.text()
  let data
  try {
    data = text ? JSON.parse(text) : null
  } catch {
    data = null
  }
  if (!res.ok) {
    const detail = data && data.detail ? data.detail : `请求失败（${res.status}）`
    throw new Error(typeof detail === 'string' ? detail : JSON.stringify(detail))
  }
  return data
}

const json = (method, body) => ({
  method,
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(body),
})

export const api = {
  health: () => request('/api/health'),
  stats: () => request('/api/stats'),

  documents: () => request('/api/documents'),
  uploadDocument: (file, title, course) => {
    const fd = new FormData()
    fd.append('file', file)
    fd.append('title', title || '')
    fd.append('course', course || '')
    return request('/api/documents', { method: 'POST', body: fd })
  },
  loadSamples: () => request('/api/documents/sample', { method: 'POST' }),
  importText: (title, course, content) => request('/api/documents/text', json('POST', { title, course, content })),
  documentDetail: (id) => request(`/api/documents/${id}`),
  reindexDocument: (id) => request(`/api/documents/${id}/reindex`, { method: 'POST' }),
  deleteDocument: (id) => request(`/api/documents/${id}`, { method: 'DELETE' }),

  ask: (question, sessionId) => request('/api/qa', json('POST', { question, session_id: sessionId ?? null })),
  sessions: () => request('/api/sessions'),
  session: (id) => request(`/api/sessions/${id}`),
  deleteSession: (id) => request(`/api/sessions/${id}`, { method: 'DELETE' }),

  createQuiz: (documentId, count) => request('/api/quizzes', json('POST', { document_id: documentId, count })),
  wrongQuiz: (knowledgeTag, count) =>
    request('/api/quizzes', json('POST', { wrong_only: true, knowledge_tag: knowledgeTag || null, count })),
  quizzes: () => request('/api/quizzes'),
  quiz: (id) => request(`/api/quizzes/${id}?with_answer=true`),
  attempt: (questionId, userAnswer, selfCorrect) =>
    request('/api/attempts', json('POST', { question_id: questionId, user_answer: userAnswer ?? '', self_correct: selfCorrect ?? null })),
  wrongQuestions: () => request('/api/wrong-questions'),

  reportPdf: async () => {
    const res = await fetch('/api/report/pdf')
    if (!res.ok) throw new Error(`导出失败（${res.status}）`)
    return res.blob()
  },
  backup: async () => {
    const res = await fetch('/api/backup')
    if (!res.ok) throw new Error(`备份失败（${res.status}）`)
    return res.blob()
  },
  clearData: () => request('/api/data/clear', { method: 'POST' }),

  exportOutline: async (id, format) => {
    const res = await fetch(`/api/export/${id}?format=${encodeURIComponent(format)}`)
    if (!res.ok) {
      let msg = `导出失败（${res.status}）`
      try {
        const data = await res.json()
        if (data && data.detail) msg = typeof data.detail === 'string' ? data.detail : msg
      } catch {
        /* 非 JSON 错误体，沿用默认提示 */
      }
      throw new Error(msg)
    }
    return res.blob()
  },

  settings: () => request('/api/settings'),
  saveSettings: (body) => request('/api/settings', json('PUT', body)),
  testSettings: () => request('/api/settings/test', { method: 'POST' }),
  systemInfo: (refresh = false) => request(`/api/system${refresh ? '?refresh=true' : ''}`),
}
