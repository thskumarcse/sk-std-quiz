import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import DashboardLayout from '../components/DashboardLayout'
import PollBarChart from '../components/PollBarChart'
import { useAuth } from '../context/AuthContext'
import api, { ensureCsrf, getErrorMessage } from '../services/api'

export default function InteractivePresent() {
  const { user } = useAuth()
  const { quizId } = useParams()
  const basePath = user.role === 'admin' ? '/admin/interactive' : '/faculty/interactive'
  const [quiz, setQuiz] = useState(null)
  const [result, setResult] = useState(null)
  const [viewIndex, setViewIndex] = useState(0)
  const [qrUrl, setQrUrl] = useState('')
  const [expanded, setExpanded] = useState(false)
  const [error, setError] = useState('')
  const [refreshing, setRefreshing] = useState(false)
  const [refreshedAt, setRefreshedAt] = useState('')

  async function loadResults(index = viewIndex) {
    const response = await api.get(`/interactive/${quizId}/results/`, {
      params: { index },
    })
    setQuiz(response.data.quiz)
    setResult(response.data.question)
    setRefreshedAt(new Date().toLocaleTimeString())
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
      const response = await api.get(`/interactive/${quizId}/qr/`, {
        params: { origin },
        responseType: 'blob',
      })
      if (!active) {
        return
      }
      setQrUrl(URL.createObjectURL(response.data))
    }
    loadResults(viewIndex).catch((err) => setError(getErrorMessage(err, 'Could not open the interactive quiz.')))
    loadQr().catch((err) => setError(getErrorMessage(err, 'Could not create the QR code.')))
    const timer = window.setInterval(() => {
      loadResults(viewIndex).catch(() => {})
    }, 2000)
    return () => {
      active = false
      window.clearInterval(timer)
    }
  }, [quizId, viewIndex])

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
      if (nextStatus === 'live') {
        setViewIndex(0)
      }
      await loadResults(nextStatus === 'live' ? 0 : viewIndex)
    } catch (err) {
      setError(getErrorMessage(err, 'Could not update the interactive quiz.'))
    }
  }

  async function setRevealed(revealed) {
    if (!result) {
      return
    }
    setError('')
    try {
      await ensureCsrf()
      await api.post(`/interactive/${quizId}/reveal/`, { revealed, question_id: result.id })
      await loadResults(viewIndex)
    } catch (err) {
      setError(getErrorMessage(err, 'Could not update the answer.'))
    }
  }

  async function refreshResults() {
    setRefreshing(true)
    setError('')
    try {
      await loadResults(viewIndex)
    } catch (err) {
      setError(getErrorMessage(err, 'Could not refresh the poll result.'))
    } finally {
      setRefreshing(false)
    }
  }

  return (
    <DashboardLayout title="Interactive Quiz">
      <section className="rounded-xl border border-rule bg-card p-6">
        <Link to={basePath} className="text-sm text-sea underline">Back to interactive quizzes</Link>
        <div className="mt-3 flex flex-wrap items-start justify-between gap-4">
          <div>
            <h1 className="font-serif text-3xl">{quiz?.title || 'Interactive Quiz'}</h1>
            {quiz && (
              <p className="mt-2 capitalize text-ink/70">{quiz.status}</p>
            )}
            <p className="mt-2 max-w-xl text-sm text-ink/70">
              Participants move through the questions on their own phones. Use this page to watch each poll.
            </p>
          </div>
          <div className="flex flex-wrap gap-3">
            <button
              type="button"
              onClick={refreshResults}
              disabled={refreshing}
              className="rounded border border-sea px-4 py-2 text-sm font-semibold text-sea disabled:opacity-60"
            >
              {refreshing ? 'Refreshing…' : 'Refresh results'}
            </button>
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
            <p className="mt-2 text-xs text-ink/60">Anyone who scans this QR code can answer and continue.</p>
          </div>
          <div>
            {result ? (
              <>
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <p className="text-sm text-ink/60">
                    Question {result.order} of {quiz?.question_count}
                  </p>
                  {refreshedAt && <p className="text-xs text-ink/50">Updated {refreshedAt}</p>}
                </div>
                <h2 className="mt-2 font-serif text-2xl">{result.question_text}</h2>
                <div className="mt-5">
                  <PollBarChart options={result.options} responses={result.responses} />
                </div>
                {result.answer_view && (
                  <div className="mt-5 rounded-xl border border-rule bg-paper p-4">
                    <p className="text-sm font-semibold text-sea">Answer or your view</p>
                    <p className="mt-2 whitespace-pre-wrap">{result.answer_view}</p>
                    <button
                      type="button"
                      onClick={() => setRevealed(!result.answer_revealed)}
                      className="mt-3 rounded border border-sea px-3 py-1.5 text-sm font-semibold text-sea"
                    >
                      {result.answer_revealed ? 'Hide from participants' : 'Show to participants'}
                    </button>
                  </div>
                )}
                <div className="mt-5 flex gap-3">
                  <button
                    type="button"
                    disabled={viewIndex === 0}
                    onClick={() => setViewIndex(viewIndex - 1)}
                    className="rounded border border-sea px-3 py-1.5 text-sm font-semibold text-sea disabled:opacity-40"
                  >
                    Previous
                  </button>
                  <button
                    type="button"
                    disabled={!quiz || viewIndex >= quiz.question_count - 1}
                    onClick={() => setViewIndex(viewIndex + 1)}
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
          <button type="button" onClick={() => setExpanded(false)} className="mt-8 rounded border border-card/40 px-4 py-2">
            Close
          </button>
        </div>
      )}
    </DashboardLayout>
  )
}
