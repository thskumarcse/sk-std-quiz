import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import PollBarChart from '../components/PollBarChart'
import api, { ensureCsrf, getErrorMessage } from '../services/api'

function participantKey() {
  const existing = window.localStorage.getItem('interactive-participant')
  if (existing) {
    return existing
  }
  const created = window.crypto.randomUUID()
  window.localStorage.setItem('interactive-participant', created)
  return created
}

function progressKey(code) {
  return `interactive-progress-${code}`
}

function readProgress(code) {
  const stored = Number(window.localStorage.getItem(progressKey(code)))
  return Number.isInteger(stored) && stored >= 0 ? stored : 0
}

export default function InteractiveJoin() {
  const { code } = useParams()
  const [session, setSession] = useState(null)
  const [questionIndex, setQuestionIndex] = useState(() => readProgress(code))
  const [finished, setFinished] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const key = participantKey()

  async function load(index = questionIndex) {
    const response = await api.get(`/interactive/join/${code}/`, {
      params: { participant_key: key, question_index: index },
    })
    setSession(response.data)
    return response.data
  }

  useEffect(() => {
    setQuestionIndex(readProgress(code))
    setFinished(false)
  }, [code])

  useEffect(() => {
    load(questionIndex).catch((err) => setError(getErrorMessage(err, 'Could not open this interactive quiz.')))
    const timer = window.setInterval(() => {
      load(questionIndex).catch(() => {})
    }, 2000)
    return () => window.clearInterval(timer)
  }, [code, questionIndex])

  function goTo(index) {
    setFinished(false)
    setQuestionIndex(index)
    window.localStorage.setItem(progressKey(code), String(index))
  }

  async function choose(optionId) {
    if (!session?.question) {
      return
    }
    setBusy(true)
    setError('')
    try {
      await ensureCsrf()
      await api.post(`/interactive/join/${code}/answer/`, {
        participant_key: key,
        question_id: session.question.id,
        option_id: optionId,
      })
      await load(questionIndex)
    } catch (err) {
      setError(getErrorMessage(err, 'Could not record the answer.'))
    } finally {
      setBusy(false)
    }
  }

  const lastIndex = Math.max(0, (session?.question_count || 1) - 1)
  const answered = Boolean(session?.selected_option_id)

  return (
    <main className="mx-auto flex min-h-screen max-w-lg flex-col justify-center px-4 py-8">
      <p className="text-sm font-semibold uppercase tracking-wider text-sea">Interactive Quiz</p>
      <h1 className="mt-2 font-serif text-4xl">{session?.title || 'Join quiz'}</h1>
      {error && <p className="mt-4 rounded bg-accent/10 px-3 py-2 text-sm text-accent">{error}</p>}
      {session?.status !== 'live' && (
        <p className="mt-6 rounded-xl border border-rule bg-card p-5 text-ink/70">
          {session?.status === 'closed'
            ? 'This interactive quiz is closed.'
            : 'Waiting for the presenter to start.'}
        </p>
      )}
      {session?.status === 'live' && finished && (
        <section className="mt-6 rounded-xl border border-rule bg-card p-5">
          <h2 className="font-serif text-2xl">You have finished</h2>
          <p className="mt-2 text-ink/70">Thank you. You can go back if you want to change an answer.</p>
          <button
            type="button"
            onClick={() => goTo(lastIndex)}
            className="mt-4 rounded border border-sea px-4 py-2 text-sm font-semibold text-sea"
          >
            Back to the last question
          </button>
        </section>
      )}
      {session?.status === 'live' && !finished && session.question && (
        <section className="mt-6">
          <p className="text-sm text-ink/60">Question {session.question.order} of {session.question_count}</p>
          <h2 className="mt-2 font-serif text-2xl">{session.question.question_text}</h2>
          <div className="mt-5 grid gap-3">
            {session.question.options.map((option) => {
              const selected = session.selected_option_id === option.id
              return (
                <button
                  key={option.id}
                  type="button"
                  disabled={busy}
                  onClick={() => choose(option.id)}
                  className={`rounded-xl border px-4 py-4 text-left text-lg ${selected ? 'border-sea bg-sea text-card' : 'border-rule bg-card'}`}
                >
                  <span className="mr-2 font-semibold">{option.label}.</span>
                  {option.option_text}
                </button>
              )
            })}
          </div>
          {answered && (
            <p className="mt-4 text-sm text-sea">Answer recorded. You can change it, then continue.</p>
          )}
          {answered && session.results && (
            <div className="mt-5">
              <PollBarChart options={session.results.options} responses={session.results.responses} />
            </div>
          )}
          {session.question.answer_view && (
            <div className="mt-5 rounded-xl border border-rule bg-card p-4">
              <p className="text-sm font-semibold text-sea">Answer or view</p>
              <p className="mt-2 whitespace-pre-wrap">{session.question.answer_view}</p>
            </div>
          )}
          <div className="mt-5 flex gap-3">
            <button
              type="button"
              disabled={questionIndex === 0}
              onClick={() => goTo(questionIndex - 1)}
              className="rounded border border-sea px-4 py-2 text-sm font-semibold text-sea disabled:opacity-40"
            >
              Previous
            </button>
            <button
              type="button"
              disabled={!answered}
              onClick={() => {
                if (questionIndex >= lastIndex) {
                  setFinished(true)
                  return
                }
                goTo(questionIndex + 1)
              }}
              className="rounded bg-sea px-4 py-2 text-sm font-semibold text-card disabled:opacity-40"
            >
              {questionIndex >= lastIndex ? 'Finish' : 'Next'}
            </button>
          </div>
        </section>
      )}
    </main>
  )
}
