import { useNavigate } from 'react-router-dom'
import { useApp } from '../AppContext'

export default function Search() {
  const { searchQuery, setSearchQuery, goTo } = useApp()
  const navigate = useNavigate()

  return (
    <section className="page">
      <h1>Поиск и анализ Shorts</h1>
      <p className="muted">
        Поиск и анализ YouTube Shorts делается через CLI: <code>python main.py "запрос"</code>. Заполни таблицу, затем перейди к сводке.
      </p>
      <label>
        Ключевые слова запроса (для сводки)
        <input
          type="text"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          placeholder="дозатор для пасты"
        />
      </label>
      <button className="primary" onClick={() => { goTo('synthesis'); navigate('/synthesis') }}>
        Далее: аналитическая сводка
      </button>
    </section>
  )
}
