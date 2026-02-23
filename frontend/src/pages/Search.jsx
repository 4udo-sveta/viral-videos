import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useApp } from '../AppContext'
import { postSearch } from '../api'

export default function Search() {
  const { searchQuery, setSearchQuery, goTo } = useApp()
  const navigate = useNavigate()
  const [clearFirst, setClearFirst] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [success, setSuccess] = useState(null)

  const handleRunSearch = async () => {
    const q = (searchQuery || '').trim()
    if (!q) {
      setError('Введи ключевые слова')
      return
    }
    setError(null)
    setSuccess(null)
    setLoading(true)
    try {
      const res = await postSearch(q, clearFirst)
      setSearchQuery(q)
      setSuccess(res.message || `Записано ${res.rows_count ?? 0} строк.`)
    } catch (e) {
      setError(e.message || 'Ошибка поиска')
    } finally {
      setLoading(false)
    }
  }

  const inputClass = 'w-full rounded-lg border border-gray-600 bg-gray-800/50 px-3 py-2 text-gray-100 placeholder-gray-500 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500'
  const btnPrimary = 'rounded-lg bg-blue-600 px-4 py-2 font-medium text-white hover:bg-blue-700 disabled:opacity-50'
  const btnSecondary = 'rounded-lg border border-gray-600 bg-gray-800 px-4 py-2 text-gray-200 hover:bg-gray-700'

  return (
    <section className="max-w-2xl space-y-5">
      <h1 className="text-2xl font-semibold text-gray-100">Поиск и анализ Shorts</h1>
      <p className="text-sm text-gray-400">
        Введи запрос — по нему найдутся YouTube Shorts, скачаются, проанализируются и запишутся в Google Таблицу. Затем можно перейти к сводке.
      </p>
      <label className="block space-y-1">
        <span className="text-sm font-medium text-gray-300">Ключевые слова запроса</span>
        <input
          type="text"
          className={inputClass}
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          placeholder="ручная соковыжималка"
        />
      </label>
      <label className="flex cursor-pointer items-center gap-2 text-sm text-gray-300">
        <input
          type="checkbox"
          className="h-4 w-4 rounded border-gray-600 bg-gray-800 text-blue-600 focus:ring-blue-500"
          checked={clearFirst}
          onChange={(e) => setClearFirst(e.target.checked)}
        />
        Очистить таблицу перед поиском (оставить только новые ролики)
      </label>
      <div className="flex flex-wrap gap-3">
        <button className={btnPrimary} onClick={handleRunSearch} disabled={loading}>
          {loading ? 'Поиск и анализ… (подожди несколько минут)' : 'Запустить поиск и анализ'}
        </button>
        <button className={btnSecondary} onClick={() => { goTo('synthesis'); navigate('/synthesis') }}>
          Далее: аналитическая сводка
        </button>
      </div>
      {success && <p className="text-green-400">{success}</p>}
      {error && <p className="text-red-400">{error}</p>}
    </section>
  )
}
