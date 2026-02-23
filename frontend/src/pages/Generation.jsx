import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useApp } from '../AppContext'
import {
  postGenerationStart,
  getGenerationStatus,
  postSubtitlesStart,
  getSubtitlesStatus,
} from '../api'

const POLL_INTERVAL = 10000

export default function Generation() {
  const { finalScript, goTo } = useApp()
  const navigate = useNavigate()
  const [step, setStep] = useState('kie')
  const [kieTaskId, setKieTaskId] = useState('')
  const [videoUrl, setVideoUrl] = useState('')
  const [zapcapVideoId, setZapcapVideoId] = useState('')
  const [zapcapTaskId, setZapcapTaskId] = useState('')
  const [resultUrl, setResultUrl] = useState('')
  const [error, setError] = useState(null)

  useEffect(() => {
    if (!finalScript) return

    let cancelled = false

    async function run() {
      try {
        const startRes = await postGenerationStart(finalScript.sora_prompt)
        if (cancelled) return
        if (startRes.status === 'failed') {
          setError(startRes.error || 'Ошибка Kie AI')
          return
        }
        setKieTaskId(startRes.video_id)

        let status = startRes.status
        let vUrl = null
        while (status === 'processing' && startRes.video_id && !cancelled) {
          await new Promise((r) => setTimeout(r, POLL_INTERVAL))
          const st = await getGenerationStatus(startRes.video_id)
          if (cancelled) return
          status = st.status
          if (status === 'completed' && st.video_url) {
            vUrl = st.video_url
            setVideoUrl(st.video_url)
            break
          }
          if (status === 'failed') {
            setError(st.error || 'Генерация видео не удалась')
            return
          }
        }

        if (!vUrl) {
          setError('Нет URL видео от Kie AI')
          return
        }

        setStep('zapcap')
        const subStart = await postSubtitlesStart(vUrl, finalScript.subtitles)
        if (cancelled) return
        if (subStart.status === 'failed') {
          setError(subStart.error || 'Ошибка Zapcap')
          return
        }
        setZapcapVideoId(subStart.video_id)
        setZapcapTaskId(subStart.task_id)

        let subStatus = subStart.status
        while (subStatus === 'processing' && subStart.video_id && subStart.task_id && !cancelled) {
          await new Promise((r) => setTimeout(r, POLL_INTERVAL))
          const st = await getSubtitlesStatus(subStart.video_id, subStart.task_id)
          if (cancelled) return
          subStatus = st.status
          if (subStatus === 'completed' && st.result_url) {
            setResultUrl(st.result_url)
            return
          }
          if (subStatus === 'failed') {
            setError(st.error || 'Ошибка субтитров')
            return
          }
        }
      } catch (e) {
        if (!cancelled) setError(e.message || 'Ошибка')
      }
    }

    run()
    return () => { cancelled = true }
  }, [finalScript])

  const btnBack = 'rounded-lg border border-gray-600 bg-gray-800 px-4 py-2 text-gray-200 hover:bg-gray-700'

  if (!finalScript) {
    return (
      <section className="max-w-2xl space-y-4">
        <p className="text-red-400">Нет утверждённого сценария. Вернись к этапу 4.</p>
        <button className={btnBack} onClick={() => { goTo('script'); navigate('/script') }}>К сценарию</button>
      </section>
    )
  }

  if (error) {
    return (
      <section className="max-w-2xl space-y-4">
        <h1 className="text-2xl font-semibold text-gray-100">Генерация видео</h1>
        <p className="text-red-400">{error}</p>
        <button className={btnBack} onClick={() => { goTo('script'); navigate('/script') }}>Вернуться к сценарию</button>
      </section>
    )
  }

  return (
    <section className="max-w-2xl space-y-5">
      <h1 className="text-2xl font-semibold text-gray-100">Генерация видео</h1>
      {step === 'kie' && (
        <p className="text-sm text-gray-400">
          {kieTaskId ? `Генерация видео в Sora… (опрос каждые ${POLL_INTERVAL / 1000} сек)` : 'Запуск генерации в Kie AI…'}
        </p>
      )}
      {videoUrl && step === 'kie' && (
        <div className="space-y-2">
          <p className="text-gray-300">Видео сгенерировано.</p>
          <video className="max-w-full rounded-lg border border-gray-700" src={videoUrl} controls />
        </div>
      )}
      {step === 'zapcap' && (
        <p className="text-sm text-gray-400">Наложение субтитров в Zapcap…</p>
      )}
      {resultUrl && (
        <>
          <p className="text-green-400">Готово! Финальное видео с субтитрами.</p>
          <div className="space-y-2">
            <video className="max-w-full rounded-lg border border-gray-700" src={resultUrl} controls />
          </div>
          <a href={resultUrl} target="_blank" rel="noreferrer" className="inline-block rounded-lg bg-blue-600 px-4 py-2 font-medium text-white hover:bg-blue-700">
            Скачать видео
          </a>
        </>
      )}
    </section>
  )
}
