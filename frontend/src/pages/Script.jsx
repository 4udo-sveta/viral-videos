import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useApp } from '../AppContext'
import { postScript, postScriptUpdate } from '../api'

export default function Script() {
  const { synthesis, brief, script, setScript, setFinalScript, goTo } = useApp()
  const navigate = useNavigate()
  const [scenario, setScenario] = useState(script.scenario)
  const [soraPrompt, setSoraPrompt] = useState(script.sora_prompt)
  const [voiceover, setVoiceover] = useState(script.voiceover)
  const [subtitles, setSubtitles] = useState(script.subtitles)
  const [loadingRegen, setLoadingRegen] = useState(false)
  const [loadingUpdate, setLoadingUpdate] = useState(false)
  const [error, setError] = useState(null)

  const handleRegenerate = async () => {
    setError(null)
    setLoadingRegen(true)
    try {
      const res = await postScript(synthesis, brief)
      setScript(res)
      setScenario(res.scenario)
      setSoraPrompt(res.sora_prompt)
      setVoiceover(res.voiceover)
      setSubtitles(res.subtitles)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoadingRegen(false)
    }
  }

  const handleUpdatePrompt = async () => {
    setError(null)
    setLoadingUpdate(true)
    try {
      const res = await postScriptUpdate(scenario, voiceover)
      setSoraPrompt(res.sora_prompt)
      setSubtitles(res.subtitles)
      setScript((prev) => ({ ...prev, sora_prompt: res.sora_prompt, subtitles: res.subtitles }))
    } catch (e) {
      setError(e.message)
    } finally {
      setLoadingUpdate(false)
    }
  }

  const handleApprove = () => {
    setFinalScript({ scenario, sora_prompt: soraPrompt, voiceover, subtitles })
    goTo('generation')
    navigate('/generation')
  }

  const textareaClass = 'w-full rounded-lg border border-gray-600 bg-gray-800/50 px-3 py-2 text-gray-100 placeholder-gray-500 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500 font-mono text-sm'
  const btnPrimary = 'rounded-lg bg-blue-600 px-4 py-2 font-medium text-white hover:bg-blue-700'
  const btnSecondary = 'rounded-lg border border-gray-600 bg-gray-800 px-4 py-2 text-gray-200 hover:bg-gray-700 disabled:opacity-50'

  return (
    <section className="max-w-3xl space-y-5">
      <h1 className="text-2xl font-semibold text-gray-100">Сценарий и правки</h1>

      <label className="block space-y-1">
        <span className="text-sm font-medium text-gray-300">Сценарий по секундам</span>
        <textarea className={textareaClass} value={scenario} onChange={(e) => setScenario(e.target.value)} rows={12} />
      </label>

      <label className="block space-y-1">
        <span className="text-sm font-medium text-gray-300">Промпт для Sora</span>
        <textarea className={textareaClass} value={soraPrompt} onChange={(e) => setSoraPrompt(e.target.value)} rows={14} />
      </label>

      <label className="block space-y-1">
        <span className="text-xs text-gray-500">Извлечён из промпта Sora. После правки нажми «Обновить промпт из сценария».</span>
        <span className="block text-sm font-medium text-gray-300">Текст озвучки</span>
        <textarea className={textareaClass} value={voiceover} onChange={(e) => setVoiceover(e.target.value)} rows={4} />
      </label>

      <label className="block space-y-1">
        <span className="text-sm font-medium text-gray-300">Субтитры для Zapcap</span>
        <textarea className={textareaClass} value={subtitles} onChange={(e) => setSubtitles(e.target.value)} rows={8} />
      </label>

      <div className="flex flex-wrap gap-3">
        <button className={btnSecondary} onClick={handleRegenerate} disabled={loadingRegen}>
          {loadingRegen ? '…' : '🔄 Перегенерировать сценарий'}
        </button>
        <button className={btnSecondary} onClick={handleUpdatePrompt} disabled={loadingUpdate}>
          {loadingUpdate ? '…' : '🔄 Обновить промпт из сценария'}
        </button>
        <button className={btnPrimary} onClick={handleApprove}>
          ✅ Утвердить и отправить на генерацию
        </button>
      </div>
      {error && <p className="text-red-400">{error}</p>}
    </section>
  )
}
