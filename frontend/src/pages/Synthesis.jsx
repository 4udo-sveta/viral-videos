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
    <section className="max-w-3xl space-y-5">
      <h1 className="text-2xl font-semibold text-gray-100">Аналитическая сводка паттернов</h1>
      <p className="text-sm text-gray-400">Ключевые слова: {keywords}</p>

      {synthesis ? (
        <>
          <div className="whitespace-pre-wrap rounded-lg border border-gray-700 bg-gray-800/50 p-5 text-sm leading-relaxed text-gray-200">
            {synthesis}
          </div>
          <button
            className="rounded-lg bg-blue-600 px-4 py-2 font-medium text-white hover:bg-blue-700"
            onClick={() => { goTo('brief'); navigate('/brief') }}
          >
            Далее: ввод товара
          </button>
        </>
      ) : (
        <>
          <p className="text-sm text-gray-400">Сводка строится по данным из таблицы. Если только что запускала поиск — данные уже по твоим ключевым словам.</p>
          <button
            className="rounded-lg bg-blue-600 px-4 py-2 font-medium text-white hover:bg-blue-700 disabled:opacity-50"
            onClick={handleGenerate}
            disabled={loading}
          >
            {loading ? 'Генерация сводки...' : 'Сгенерировать сводку'}
          </button>
          {error && <p className="text-red-400">{error}</p>}
        </>
      )}
    </section>
  )
}
