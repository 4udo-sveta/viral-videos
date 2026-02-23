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

  return (
    <section className="page">
      <h1>Ввод данных о товаре</h1>

      <label>
        Тема / продукт / идея ролика *
        <input
          type="text"
          value={topic}
          onChange={(e) => setTopic(e.target.value)}
          placeholder="Например: кухонный органайзер с AliExpress, или: как начать инвестировать"
        />
      </label>

      <label>
        Формат *
        <select value={format} onChange={(e) => setFormat(e.target.value)} disabled={loadingFormats}>
          <option value="">— выбрать —</option>
          {formats.map((f) => (
            <option key={f} value={f}>{f}</option>
          ))}
        </select>
      </label>

      <label>
        Тональность *
        <select value={tone} onChange={(e) => setTone(e.target.value)}>
          <option value="">— выбрать —</option>
          {TONES.map((t) => (
            <option key={t} value={t}>{t}</option>
          ))}
        </select>
      </label>

      <details open={expandExtra} onToggle={(e) => setExpandExtra(e.target.open)}>
        <summary>Дополнительно</summary>
        <label>
          Ключевой месседж / УТП
          <input
            type="text"
            value={keyMessage}
            onChange={(e) => setKeyMessage(e.target.value)}
            placeholder="Главная мысль или уникальное преимущество"
          />
        </label>
        <label>
          Целевая аудитория
          <input
            type="text"
            value={targetAudience}
            onChange={(e) => setTargetAudience(e.target.value)}
            placeholder="Кто должен это смотреть"
          />
        </label>
        <label>
          Дополнительный контекст
          <textarea
            value={additionalContext}
            onChange={(e) => setAdditionalContext(e.target.value)}
            placeholder="Стиль, референсы, что включить или исключить"
            rows={3}
          />
        </label>
      </details>

      <button className="primary" onClick={handleGenerate} disabled={!valid || loadingScript}>
        {loadingScript ? 'Генерация сценария...' : 'Сгенерировать сценарий'}
      </button>
      {error && <p className="error">{error}</p>}
    </section>
  )
}
