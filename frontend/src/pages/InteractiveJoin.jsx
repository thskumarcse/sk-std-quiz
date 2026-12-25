import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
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

export default function InteractiveJoin() {
  const { code } = useParams()
  const [session, setSession] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const key = participantKey()

  async function load() {
    const response = await api.get(`/interactive/join/${code}/`, {
      params: { participant_key: key },
    })
    setSession(response.data)
  }

  useEffect(() => {
    load().catch((err) => setError(getErrorMessage(err, 'Could not open this interactive quiz.')))
    const timer = window.setInterval(() => {
      load().catch(() => {})
    }, 2000)
    return () => window.clearInterval(timer)
  }, [code])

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
      await load()
    } catch (err) {
      setError(getErrorMessage(err, 'Could not record the answer.'))
    } finally {
      setBusy(false)
    }
  }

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
      {session?.status === 'live' && session.question && (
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
          {session.selected_option_id && (
            <p className="mt-4 text-sm text-sea">Answer recorded. You can change it while this question is open.</p>
          )}
          {session.question.answer_view && (
            <div className="mt-5 rounded-xl border border-rule bg-card p-4">
              <p className="text-sm font-semibold text-sea">Answer or view</p>
              <p className="mt-2 whitespace-pre-wrap">{session.question.answer_view}</p>
            </div>
          )}
        </section>
      )}
    </main>
  )
}
