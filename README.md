# Viral Shorts — сбор и разбор YouTube Shorts

Поиск Shorts по ключевым словам → топ по просмотрам → анализ через Gemini (сценарий, хук, текст на экране) → выгрузка в Google Sheets. Язык: русский.

## Установка

```bash
cd "/Users/alena/Documents/cursor/viral video"
python3 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Нужен **ffmpeg** (для yt-dlp):

```bash
brew install ffmpeg
```

## Настройка

1. Скопируй `.env.example` в `.env` и заполни переменные.

2. **YouTube Data API v3**
   - [Google Cloud Console](https://console.cloud.google.com/) → новый проект → APIs & Services → Enable API → YouTube Data API v3.
   - Create credentials → API Key. В `.env`: `YOUTUBE_API_KEY=...`

3. **Gemini API**
   - Ключ в [Google AI Studio](https://aistudio.google.com/apikey) или в Cloud. В `.env`: `GEMINI_API_KEY=...`
   - Для анализа видео подойдут модели с поддержкой видео, например `gemini-2.0-flash` или `gemini-2.5-flash`. Модель задаётся в `video_analysis.py` (переменная в `analyze_video_file`).

4. **Google Sheets**
   - В том же проекте Cloud (или новом): Enable Google Sheets API и Google Drive API.
   - IAM → Service Accounts → Create → Create key (JSON). Сохрани файл в `credentials/service_account.json`.
   - Создай таблицу в Google Sheets, открой доступ на редактирование для email сервисного аккаунта (из JSON: `client_email`).
   - ID таблицы возьми из URL: `https://docs.google.com/spreadsheets/d/SPREADSHEET_ID/edit` → в `.env`: `GOOGLE_SHEET_ID=SPREADSHEET_ID`, `GOOGLE_SHEETS_CREDENTIALS_PATH=./credentials/service_account.json`.

## Запуск

### Веб-интерфейс (Streamlit)

Все этапы генерации видео — от аналитической сводки до отправки в Sora и Zapcap — в одном интерфейсе:

```bash
# из корня проекта, с активированным venv
streamlit run app.py
```

Или одной командой (без активации venv):

```bash
cd "/Users/alena/Documents/cursor/viral video"
./venv/bin/streamlit run app.py
```

Откроется браузер (обычно http://localhost:8501). В сайдбаре — этапы:

1. **Поиск и анализ** — введи ключевые слова, перейди к сводке (сам поиск Shorts делается через CLI, см. ниже).
2. **Аналитическая сводка** — кнопка «Сгенерировать сводку» читает данные из Google Таблицы и строит сводку паттернов.
3. **Ввод товара** — тема/идея ролика, формат, тональность, опционально УТП и ЦА.
4. **Сценарий и правки** — сценарий, промпт для Sora, озвучка, субтитры; можно править и перегенерировать части.
5. **Генерация видео** — отправка в Kie AI (Sora), затем наложение субтитров в Zapcap.

Для этапов 2–5 нужны: заполненная таблица (запусти сначала CLI по запросу), в `.env` — `KIE_API_KEY` или `GEMINI_API_KEY`, для этапа 5 — `KIE_AI_API_KEY`, `ZAPCAP_API_KEY`.

### React-фронт + FastAPI (деплой на Vercel)

Фронт на React (Vite) и бэкенд на FastAPI разделены: фронт можно выложить на **Vercel**, бэкенд — на Railway, Render или свой сервер.

**Локально:**

1. Запуск API (из корня проекта):
   ```bash
   ./venv/bin/pip install fastapi uvicorn
   ./venv/bin/uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
   ```
2. Запуск фронта:
   ```bash
   cd frontend && npm install && npm run dev
   ```
   Открой http://localhost:5173. В `frontend/.env` задай `VITE_API_URL=http://localhost:8000`.

**Деплой: Git + Vercel**

1. **Пуш в Git**
   - Создай репозиторий на GitHub (или GitLab). Не добавляй README — репозиторий может быть пустым.
   - В корне проекта:
   ```bash
   git remote add origin https://github.com/ТВОЙ_ЛОГИН/viral-video.git
   git push -u origin main
   ```
   (подставь свой URL репозитория)

2. **Подключение к Vercel**
   - Зайди на [vercel.com](https://vercel.com) → Add New → Project → Import Git Repository.
   - Выбери репозиторий. Vercel подхватит настройки из `vercel.json` (сборка фронта из `frontend/`, вывод в `frontend/dist`).
   - В Settings → Environment Variables добавь **VITE_API_URL** = URL твоего бэкенда (если бэкенд пока локальный — при открытии сайта с Vercel запросы к API не пройдут; для продакшена разверни API на Railway, Render и т.п. и укажи этот URL).
   - Deploy.

Бэкенд (FastAPI) на Vercel не запускается — только статика React. API нужно держать отдельно (локально или на Railway/Render) и указать его адрес в `VITE_API_URL`.

### CLI (поиск и анализ Shorts)

- Поиск по запросу, топ-5 по просмотрам, запись в таблицу:
  ```bash
  python main.py "как накачать пресс"
  ```

- Топ-5:
  ```bash
  python main.py "лайфхаки для кухни" --top 5
  ```

- Только очистить таблицу (заголовки остаются):
  ```bash
  python main.py --clear
  ```

Очистку раз в день можно повесить в cron:

```bash
0 4 * * * cd /path/to/viral\ video && /path/to/venv/bin/python main.py --clear
```

## Структура таблицы

| video_id | ссылка | название | описание | теги | канал | просмотры | длительность_сек | опубликовано | сценарий_озвучка | хук | текст_на_экране |

## Что можно поменять

- **Модель Gemini**: в `video_analysis.py` в вызове `client.models.generate_content` — параметр `model` (например `gemini-2.5-flash`).
- **Количество в топе по умолчанию**: в `config.py` — `top_n`.
- **Папка загрузок**: в `config.py` — `downloads_dir`.
