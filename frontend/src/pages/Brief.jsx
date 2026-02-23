import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useApp } from '../AppContext'
import { postFormats, postScript } from '../api'

export default function Brief() {
  const { synthesis, brief, setBrief, setScript, goTo, TONES } = useApp()
  const navigate = useNavigate()
  const [formats, setFormats] = useState(['товар в действии', 'распаковка', 'до/после'])
  const [loadingFormats, setLoadingFormats] = useState(false)
  const [loadingScript, setLoadingScript] = useState(false)
  const [error, setError] = useState(null)
  const [expandExtra, setExpandExtra] = useState(false)

  const [topic, setTopic] = useState(brief.topic || '')
  const [format, setFormat] = useState(brief.format || '')
  const [tone, setTone] = useState(brief.tone || '')
  const [keyMessage, setKeyMessage] = useState(brief.key_message || '')
  const [targetAudience, setTargetAudience] = useState(brief.target_audience || '')
  const [additionalContext, setAdditionalContext] = useState(brief.additional_context || '')

  useEffect(() => {
    if (synthesis) {
      setLoadingFormats(true)
      postFormats(synthesis)
        .then((r) => setFormats(r.formats?.length ? r.formats : ['товар в действии', 'распаковка', 'до/после']))
        .catch(() => {})
        .finally(() => setLoadingFormats(false))
    }
  }, [synthesis])

  const valid = topic.trim() && format && tone

  const handleGenerate = async () => {
    setError(null)
    setLoadingScript(true)
    const b = {
      topic: topic.trim(),
      format,
      tone,
      key_message: keyMessage.trim(),
      target_audience: targetAudience.trim(),
      additional_context: additionalContext.trim(),
    }
    setBrief(b)
    try {
      const res = await postScript(synthesis, b)
      setScript({
        scenario: res.scenario || '',
        sora_prompt: res.sora_prompt || '',
        voiceover: res.voiceover || '',
        subtitles: res.subtitles || '',
      })
      goTo('script')
      navigate('/script')
    } catch (e) {
      setError(e.message || 'Ошибка генерации сценария')
    } finally {
      setLoadingScript(false)
    }
  }

  const inputClass = 'w-full rounded-lg border border-gray-600 bg-gray-800/50 px-3 py-2 text-gray-100 placeholder-gray-500 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500'
  const labelClass = 'block space-y-1'
  const labelText = 'text-sm font-medium text-gray-300'

  return (
    <section className="max-w-2xl space-y-5">
      <h1 className="text-2xl font-semibold text-gray-100">Ввод данных о товаре</h1>

      <label className={labelClass}>
        <span className={labelText}>Тема / продукт / идея ролика *</span>
        <input
          type="text"
          className={inputClass}
          value={topic}
          onChange={(e) => setTopic(e.target.value)}
          placeholder="Например: кухонный органайзер с AliExpress, или: как начать инвестировать"
        />
      </label>

      <label className={labelClass}>
        <span className={labelText}>Формат *</span>
        <select
          className={inputClass}
          value={format}
          onChange={(e) => setFormat(e.target.value)}
          disabled={loadingFormats}
        >
          <option value="">— выбрать —</option>
          {formats.map((f) => (
            <option key={f} value={f}>{f}</option>
          ))}
        </select>
      </label>

      <label className={labelClass}>
        <span className={labelText}>Тональность *</span>
        <select className={inputClass} value={tone} onChange={(e) => setTone(e.target.value)}>
          <option value="">— выбрать —</option>
          {TONES.map((t) => (
            <option key={t} value={t}>{t}</option>
          ))}
        </select>
      </label>

      <details open={expandExtra} onToggle={(e) => setExpandExtra(e.target.open)} className="rounded-lg border border-gray-700 bg-gray-800/30 p-4">
        <summary className="cursor-pointer font-medium text-gray-300">Дополнительно</summary>
        <div className="mt-4 space-y-4">
          <label className={labelClass}>
            <span className={labelText}>Ключевой месседж / УТП</span>
            <input
              type="text"
              className={inputClass}
              value={keyMessage}
              onChange={(e) => setKeyMessage(e.target.value)}
              placeholder="Главная мысль или уникальное преимущество"
            />
          </label>
          <label className={labelClass}>
            <span className={labelText}>Целевая аудитория</span>
            <input
              type="text"
              className={inputClass}
              value={targetAudience}
              onChange={(e) => setTargetAudience(e.target.value)}
              placeholder="Кто должен это смотреть"
            />
          </label>
          <label className={labelClass}>
            <span className={labelText}>Дополнительный контекст</span>
            <textarea
              className={inputClass + ' min-h-[80px] resize-y'}
              value={additionalContext}
              onChange={(e) => setAdditionalContext(e.target.value)}
              placeholder="Стиль, референсы, что включить или исключить"
              rows={3}
            />
          </label>
        </div>
      </details>

      <button
        className="rounded-lg bg-blue-600 px-4 py-2 font-medium text-white hover:bg-blue-700 disabled:opacity-50"
        onClick={handleGenerate}
        disabled={!valid || loadingScript}
      >
        {loadingScript ? 'Генерация сценария...' : 'Сгенерировать сценарий'}
      </button>
      {error && <p className="text-red-400">{error}</p>}
    </section>
  )
}
