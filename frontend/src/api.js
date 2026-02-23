const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000'

async function request(path, options = {}) {
  const url = `${API_BASE}${path}`
  const res = await fetch(url, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(err.detail || res.statusText)
  }
  return res.json()
}

export async function postSynthesis(keywords) {
  return request('/api/synthesis', {
    method: 'POST',
    body: JSON.stringify({ keywords }),
  })
}

export async function postFormats(synthesis) {
  return request('/api/formats', {
    method: 'POST',
    body: JSON.stringify({ synthesis }),
  })
}

export async function postScript(synthesis, brief) {
  return request('/api/script', {
    method: 'POST',
    body: JSON.stringify({ synthesis, brief }),
  })
}

export async function postScriptUpdate(scenario, voiceover) {
  return request('/api/script/update', {
    method: 'POST',
    body: JSON.stringify({ scenario, voiceover }),
  })
}

export async function postGenerationStart(sora_prompt) {
  return request('/api/generation/start', {
    method: 'POST',
    body: JSON.stringify({ sora_prompt }),
  })
}

export async function getGenerationStatus(task_id) {
  return request(`/api/generation/status?task_id=${encodeURIComponent(task_id)}`)
}

export async function postSubtitlesStart(video_url, subtitles_text) {
  return request('/api/subtitles/start', {
    method: 'POST',
    body: JSON.stringify({ video_url, subtitles_text }),
  })
}

export async function getSubtitlesStatus(video_id, task_id) {
  return request(
    `/api/subtitles/status?video_id=${encodeURIComponent(video_id)}&task_id=${encodeURIComponent(task_id)}`
  )
}

export async function getHealth() {
  return request('/api/health')
}

/** Долгий запрос: поиск Shorts, скачивание, анализ, запись в таблицу (может занять несколько минут). */
export async function postSearch(query, clearFirst = false, topN = null) {
  return request('/api/search', {
    method: 'POST',
    body: JSON.stringify({ query: String(query).trim(), clear_first: clearFirst, top_n: topN }),
  })
}
