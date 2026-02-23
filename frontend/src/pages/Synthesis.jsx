import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useApp } from '../AppContext'
import { postSynthesis } from '../api'

export default function Synthesis() {
  const { searchQuery, synthesis, setSynthesis, goTo } = useApp()
  const navigate = useNavigate()
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const keywords = searchQuery || 'товарная тематика'

  const handleGenerate = async () => {
    setError(null)
    setLoading(true)
    try {
      const res = await postSynthesis(keywords)
      if (res.synthesis && !res.synthesis.toLowerCase().includes('нет данных')) {
        setSynthesis(res.synthesis)
      } else {
        setError(res.synthesis || 'Не удалось сгенерировать сводку.')
      }
    } catch (e) {
      setError(e.message || 'Ошибка API')
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="page">
      <h1>Аналитическая сводка паттернов</h1>
      <p className="muted">Ключевые слова: {keywords}</p>

      {synthesis ? (
        <>
          <div className="card markdown-block">{synthesis}</div>
          <button className="primary" onClick={() => { goTo('brief'); navigate('/brief') }}>
            Далее: ввод товара
          </button>
        </>
      ) : (
        <>
          <p className="muted">Данные берутся из Google Таблицы (ID из .env). Сначала запусти поиск через CLI.</p>
          <button className="primary" onClick={handleGenerate} disabled={loading}>
            {loading ? 'Генерация сводки...' : 'Сгенерировать сводку'}
          </button>
          {error && <p className="error">{error}</p>}
        </>
      )}
    </section>
  )
}
