import { createContext, useContext, useState, useCallback } from 'react'

const AppContext = createContext(null)

const STAGES = [
  { id: 'search', label: '1. Поиск и анализ' },
  { id: 'synthesis', label: '2. Аналитическая сводка' },
  { id: 'brief', label: '3. Ввод товара' },
  { id: 'script', label: '4. Сценарий и правки' },
  { id: 'generation', label: '5. Генерация видео' },
]

const TONES = [
  'информационная',
  'эмоциональная',
  'провокационная',
  'ASMR-спокойная',
  'юмористическая',
  'экспертная',
  'сторителлинг',
  'мотивационная',
]

export function AppProvider({ children }) {
  const [stage, setStage] = useState('search')
  const [searchQuery, setSearchQuery] = useState('')
  const [synthesis, setSynthesis] = useState('')
  const [brief, setBrief] = useState({})
  const [script, setScript] = useState({ scenario: '', sora_prompt: '', voiceover: '', subtitles: '' })
  const [finalScript, setFinalScript] = useState(null)

  const goTo = useCallback((s) => {
    setStage(s)
    return s
  }, [])

  const value = {
    stage,
    setStage,
    goTo,
    searchQuery,
    setSearchQuery,
    synthesis,
    setSynthesis,
    brief,
    setBrief,
    script,
    setScript,
    finalScript,
    setFinalScript,
    STAGES,
    TONES,
  }

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>
}

export function useApp() {
  const ctx = useContext(AppContext)
  if (!ctx) throw new Error('useApp must be used inside AppProvider')
  return ctx
}
