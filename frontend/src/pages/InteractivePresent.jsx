import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import DashboardLayout from '../components/DashboardLayout'
import { useAuth } from '../context/AuthContext'
import api, { ensureCsrf, getErrorMessage } from '../services/api'

export default function InteractivePresent() {
  const { user } = useAuth()
  const { quizId } = useParams()
  const basePath = user.role === 'admin' ? '/admin/interactive' : '/faculty/interactive'
  const [quiz, setQuiz] = useState(null)
  const [result, setResult] = useState(null)
  const [qrUrl, setQrUrl] = useState('')
  const [joinOrigin, setJoinOrigin] = useState(window.location.origin)
  const [expanded, setExpanded] = useState(false)
  const [error, setError] = useState('')

  async function loadResults() {
    const response = await api.get(`/interactive/${quizId}/results/`)
    setQuiz(response.data.quiz)
    setResult(response.data.question)
  }

  useEffect(() => {
    let active = true
    async function loadQr() {
      let origin = window.location.origin
      if (window.location.hostname === '127.0.0.1' || window.location.hostname === 'localhost') {
        const originResponse = await api.get('/interactive/join-origin/')
        origin = originResponse.data.origin
      }
      if (!active) {
        return
      }
      setJoinOrigin(origin)
      const response = await api.get(`/interactive/${quizId}/qr/`, {
        params: { origin },
        responseType: 'blob',
      })
      if (!active) {
        return
      }
      setQrUrl(URL.createObjectURL(response.data))
    }
    loadResults().catch((err) => setError(getErrorMessage(err, 'Could not open the interactive quiz.')))
    loadQr().catch((err) => setError(getErrorMessage(err, 'Could not create the QR code.')))
    const timer = window.setInterval(() => {
      loadResults().catch(() => {})
    }, 2000)
    return () => {
      active = false
      window.clearInterval(timer)
    }
  }, [quizId])

  useEffect(() => () => {
    if (qrUrl) {
      URL.revokeObjectURL(qrUrl)
    }
  }, [qrUrl])

  async function setLive(nextStatus) {
    setError('')
    try {
      await ensureCsrf()
      await api.post(`/interactive/${quizId}/${nextStatus}/`)
      await loadResults()
    } catch (err) {
      setError(getErrorMessage(err, 'Could not update the interactive quiz.'))
    }
  }

  async function setRevealed(revealed) {
    setError('')
    try {
      await ensureCsrf()
      await api.post(`/interactive/${quizId}/reveal/`, { revealed })
      await loadResults()
    } catch (err) {
      setError(getErrorMessage(err, 'Could not update the answer.'))
    }
  }

  async function showQuestion(index) {
    setError('')
    try {
      await ensureCsrf()
      await api.post(`/interactive/${quizId}/question/`, { current_index: index })
      await loadResults()
    } catch (err) {
      setError(getErrorMessage(err, 'Could not change the question.'))
    }
  }

  const joinUrl = quiz ? `${joinOrigin}/join/${quiz.join_code}` : ''
  const maxCount = Math.max(1, ...(result?.options || []).map((option) => option.count))

  return (
    <DashboardLayout title="Interactive Quiz">
      <section className="rounded-xl border border-rule bg-card p-6">
        <Link to={basePath} className="text-sm text-sea underline">Back to interactive quizzes</Link>
        <div className="mt-3 flex flex-wrap items-start justify-between gap-4">
          <div>
            <h1 className="font-serif text-3xl">{quiz?.title || 'Interactive Quiz'}</h1>
            {quiz && (
              <p className="mt-2 text-ink/70">
                Join code <span className="font-semibold tracking-widest">{quiz.join_code}</span>
                {' · '}
                <span className="capitalize">{quiz.status}</span>
              </p>
            )}
          </div>
          <div className="flex gap-3">
            {quiz?.status !== 'live' && (
              <button type="button" onClick={() => setLive('live')} className="rounded bg-sea px-4 py-2 text-sm font-semibold text-card">
                Start live
              </button>
            )}
            {quiz?.status === 'live' && (
              <button type="button" onClick={() => setLive('close')} className="rounded border border-accent px-4 py-2 text-sm font-semibold text-accent">
                Close
              </button>
            )}
          </div>
        </div>
        {error && <p className="mt-4 rounded bg-accent/10 px-3 py-2 text-sm text-accent">{error}</p>}
        <div className="mt-6 grid gap-6 lg:grid-cols-[280px_1fr]">
          <div className="rounded-xl border border-rule bg-paper p-4 text-center">
            {qrUrl && (
              <button type="button" onClick={() => setExpanded(true)} className="mx-auto block">
                <img src={qrUrl} alt="Join QR code" className="h-52 w-52 bg-white p-2" />
              </button>
            )}
            <button type="button" onClick={() => setExpanded(true)} className="mt-3 text-sm text-sea underline">
              Expand QR code
            </button>
            <p className="mt-2 break-all text-xs text-ink/60">{joinUrl}</p>
          </div>
          <div>
            {result ? (
              <>
                <p className="text-sm text-ink/60">
                  Question {result.order} of {quiz?.question_count} · {result.responses} response{result.responses === 1 ? '' : 's'}
                </p>
                <h2 className="mt-2 font-serif text-2xl">{result.question_text}</h2>
                <div className="mt-5 grid gap-3">
                  {result.options.map((option) => (
                    <div key={option.id}>
                      <div className="mb-1 flex justify-between text-sm">
                        <span className="pr-3">{option.label}. {option.option_text}</span>
                        <span>{option.count} · {option.percentage}%</span>
                      </div>
                      <div className="h-8 overflow-hidden rounded bg-paper">
                        <div
                          className="h-full bg-sea"
                          style={{ width: `${(option.count / maxCount) * 100}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
                {result.answer_view && (
                  <div className="mt-5 rounded-xl border border-rule bg-paper p-4">
                    <p className="text-sm font-semibold text-sea">Answer or your view</p>
                    <p className="mt-2 whitespace-pre-wrap">{result.answer_view}</p>
                    <button
                      type="button"
                      onClick={() => setRevealed(!quiz?.answer_revealed)}
                      className="mt-3 rounded border border-sea px-3 py-1.5 text-sm font-semibold text-sea"
                    >
                      {quiz?.answer_revealed ? 'Hide from participants' : 'Show to participants'}
                    </button>
                  </div>
                )}
                <div className="mt-5 flex gap-3">
                  <button
                    type="button"
                    disabled={!quiz || quiz.current_index === 0}
                    onClick={() => showQuestion(quiz.current_index - 1)}
                    className="rounded border border-sea px-3 py-1.5 text-sm font-semibold text-sea disabled:opacity-40"
                  >
                    Previous
                  </button>
                  <button
                    type="button"
                    disabled={!quiz || quiz.current_index >= quiz.question_count - 1}
                    onClick={() => showQuestion(quiz.current_index + 1)}
                    className="rounded border border-sea px-3 py-1.5 text-sm font-semibold text-sea disabled:opacity-40"
                  >
                    Next
                  </button>
                </div>
              </>
            ) : (
              <p className="text-sm text-ink/70">Add a question before presenting.</p>
            )}
          </div>
        </div>
      </section>
      {expanded && (
        <div className="fixed inset-0 z-50 flex flex-col items-center justify-center bg-ink text-card">
          <p className="text-sm uppercase tracking-[0.25em] text-card/70">Scan to join</p>
          <h2 className="mt-3 font-serif text-4xl">{quiz?.title}</h2>
          {qrUrl && <img src={qrUrl} alt="Join QR code" className="mt-8 h-[70vh] w-[70vh] max-w-[90vw] bg-white p-6" />}
          <p className="mt-6 text-3xl font-semibold tracking-[0.4em]">{quiz?.join_code}</p>
          <button type="button" onClick={() => setExpanded(false)} className="mt-8 rounded border border-card/40 px-4 py-2">
            Close
          </button>
        </div>
      )}
    </DashboardLayout>
  )
}
