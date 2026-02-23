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

  return (
    <section className="page">
      <h1>Сценарий и правки</h1>

      <label>
        Сценарий по секундам
        <textarea value={scenario} onChange={(e) => setScenario(e.target.value)} rows={12} />
      </label>

      <label>
        Промпт для Sora
        <textarea value={soraPrompt} onChange={(e) => setSoraPrompt(e.target.value)} rows={14} />
      </label>

      <label>
        <span className="label-caption">Извлечён из промпта Sora. После правки нажми «Обновить промпт из сценария».</span>
        Текст озвучки
        <textarea value={voiceover} onChange={(e) => setVoiceover(e.target.value)} rows={4} />
      </label>

      <label>
        Субтитры для Zapcap
        <textarea value={subtitles} onChange={(e) => setSubtitles(e.target.value)} rows={8} />
      </label>

      <div className="button-row">
        <button onClick={handleRegenerate} disabled={loadingRegen}>
          {loadingRegen ? '…' : '🔄 Перегенерировать сценарий'}
        </button>
        <button onClick={handleUpdatePrompt} disabled={loadingUpdate}>
          {loadingUpdate ? '…' : '🔄 Обновить промпт из сценария'}
        </button>
        <button className="primary" onClick={handleApprove}>
          ✅ Утвердить и отправить на генерацию
        </button>
      </div>
      {error && <p className="error">{error}</p>}
    </section>
  )
}
