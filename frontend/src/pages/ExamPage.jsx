import { useEffect, useMemo, useRef, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import api, { ensureCsrf, getErrorMessage } from '../services/api'

function remainingLabel(deadline) {
  const remaining = Math.max(0, new Date(deadline).getTime() - Date.now())
  const minutes = Math.floor(remaining / 60000)
  const seconds = Math.floor((remaining % 60000) / 1000)
  return `${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`
}

export default function ExamPage() {
  const { attemptId } = useParams()
  const navigate = useNavigate()
  const [attempt, setAttempt] = useState(null)
  const [currentIndex, setCurrentIndex] = useState(0)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [clock, setClock] = useState('')
  const autoSubmitted = useRef(false)

  const question = attempt?.questions?.[currentIndex]
  const answeredCount = useMemo(
    () => attempt?.questions?.filter((item) => item.selected_label).length || 0,
    [attempt],
  )

  async function loadAttempt() {
    const response = await api.get(`/student/attempts/${attemptId}/`)
    setAttempt(response.data.attempt)
    if (response.data.attempt.status === 'submitted') {
      navigate('/student', { replace: true })
    }
  }

  useEffect(() => {
    loadAttempt().catch((err) => {
      setError(getErrorMessage(err, 'Could not load the quiz.'))
    })
  }, [attemptId])

  useEffect(() => {
    if (!attempt?.deadline_at || attempt.status !== 'in_progress') {
      return undefined
    }
    const timer = setInterval(() => {
      setClock(remainingLabel(attempt.deadline_at))
      if (new Date(attempt.deadline_at).getTime() <= Date.now() && !autoSubmitted.current) {
        autoSubmitted.current = true
        handleSubmit(true)
      }
    }, 1000)
    setClock(remainingLabel(attempt.deadline_at))
    return () => clearInterval(timer)
  }, [attempt?.deadline_at, attempt?.status])

  async function saveAnswer(label) {
    if (!question || attempt.status !== 'in_progress') {
      return
    }
    setError('')
    try {
      await ensureCsrf()
      await api.post(`/student/attempts/${attemptId}/answer/`, {
        question_id: question.id,
        selected_label: label,
      })
      setAttempt((current) => ({
        ...current,
        questions: current.questions.map((item) => (
          item.id === question.id ? { ...item, selected_label: label } : item
        )),
      }))
    } catch (err) {
      setError(getErrorMessage(err, 'Could not save the answer.'))
    }
  }

  async function handleSubmit(auto = false) {
    if (busy) {
      return
    }
    if (!auto && !window.confirm('Submit this quiz now?')) {
      return
    }
    setBusy(true)
    setError('')
    try {
      await ensureCsrf()
      await api.post(`/student/attempts/${attemptId}/submit/`)
      navigate('/student', { replace: true })
    } catch (err) {
      setError(getErrorMessage(err, 'Could not submit the quiz.'))
      setBusy(false)
    }
  }

  if (!attempt && !error) {
    return (
      <div className="flex min-h-screen items-center justify-center text-sea">
        Loading quiz…
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-paper">
      <header className="border-b border-rule bg-ink text-card">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-4 py-4">
          <div>
            <p className="font-serif text-lg">{attempt?.quiz_title || 'Quiz'}</p>
            <p className="text-sm text-card/70">{attempt?.subject_code}</p>
          </div>
          <div className="text-right">
            <p className="text-xs uppercase tracking-wide text-card/70">Time left</p>
            <p className="font-serif text-2xl">{clock || '--:--'}</p>
          </div>
        </div>
      </header>

      <main className="mx-auto grid max-w-5xl gap-6 px-4 py-6 md:grid-cols-[220px_1fr]">
        <aside className="h-fit rounded-xl border border-rule bg-card p-4">
          <p className="text-sm font-semibold">Questions</p>
          <p className="mt-1 text-xs text-ink/60">
            {answeredCount} of {attempt?.questions?.length || 0} answered
          </p>
          <div className="mt-3 grid grid-cols-4 gap-2">
            {attempt?.questions?.map((item, index) => (
              <button
                key={item.id}
                type="button"
                onClick={() => setCurrentIndex(index)}
                className={`rounded border px-2 py-2 text-sm ${
                  index === currentIndex
                    ? 'border-sea bg-sea text-card'
                    : item.selected_label
                      ? 'border-sea bg-paper'
                      : 'border-rule'
                }`}
              >
                {index + 1}
              </button>
            ))}
          </div>
          <button
            type="button"
            onClick={() => handleSubmit(false)}
            disabled={busy}
            className="mt-4 w-full rounded bg-accent px-3 py-2 text-sm font-semibold text-card disabled:opacity-60"
          >
            Submit quiz
          </button>
        </aside>

        <section className="rounded-xl border border-rule bg-card p-6">
          {error && <p className="mb-4 rounded bg-accent/10 px-3 py-2 text-sm text-accent">{error}</p>}
          {attempt?.instructions && currentIndex === 0 && (
            <p className="mb-4 text-sm text-ink/70">{attempt.instructions}</p>
          )}
          {question && (
            <>
              <p className="text-sm text-ink/60">
                Question {currentIndex + 1} · {question.marks} mark{question.marks === 1 ? '' : 's'}
              </p>
              <h1 className="mt-2 font-serif text-2xl">{question.question_text}</h1>
              <div className="mt-6 grid gap-3">
                {question.options.map((option) => (
                  <button
                    key={option.label}
                    type="button"
                    onClick={() => saveAnswer(option.label)}
                    className={`rounded border px-4 py-3 text-left ${
                      question.selected_label === option.label
                        ? 'border-sea bg-paper'
                        : 'border-rule'
                    }`}
                  >
                    <span className="mr-2 font-semibold">{option.label}.</span>
                    {option.option_text}
                  </button>
                ))}
              </div>
              <div className="mt-6 flex justify-between">
                <button
                  type="button"
                  disabled={currentIndex === 0}
                  onClick={() => setCurrentIndex((index) => index - 1)}
                  className="rounded border border-rule px-4 py-2 text-sm disabled:opacity-50"
                >
                  Previous
                </button>
                <button
                  type="button"
                  disabled={currentIndex >= (attempt.questions.length - 1)}
                  onClick={() => setCurrentIndex((index) => index + 1)}
                  className="rounded border border-rule px-4 py-2 text-sm disabled:opacity-50"
                >
                  Next
                </button>
              </div>
            </>
          )}
        </section>
      </main>
    </div>
  )
}
