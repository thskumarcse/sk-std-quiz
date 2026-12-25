import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import DashboardLayout from '../components/DashboardLayout'
import api, { ensureCsrf, getErrorMessage } from '../services/api'

function formatWhen(value) {
  return value ? new Date(value).toLocaleString() : 'Waiting for faculty to start'
}

export default function StudentQuizzes() {
  const [quizzes, setQuizzes] = useState([])
  const [error, setError] = useState('')
  const [busyId, setBusyId] = useState(null)

  useEffect(() => {
    api.get('/student/quizzes/')
      .then((response) => setQuizzes(response.data.quizzes))
      .catch((err) => setError(getErrorMessage(err, 'Could not load quizzes.')))
  }, [])

  async function handleStart(quiz) {
    setBusyId(quiz.id)
    setError('')
    try {
      await ensureCsrf()
      const response = await api.post(`/student/quizzes/${quiz.id}/start/`)
      window.location.assign(`/student/attempts/${response.data.attempt.id}`)
    } catch (err) {
      setError(getErrorMessage(err, 'Could not start the quiz.'))
      setBusyId(null)
    }
  }

  return (
    <DashboardLayout title="Available quizzes">
      <section className="rounded-xl border border-rule bg-card p-6">
        <h1 className="font-serif text-3xl">Available quizzes</h1>
        <p className="mt-2 text-ink/70">
          Quizzes assigned to your class or to you appear here after they are published.
        </p>
        {error && <p className="mt-4 rounded bg-accent/10 px-3 py-2 text-sm text-accent">{error}</p>}
      </section>

      <div className="mt-6 grid gap-4">
        {quizzes.length === 0 ? (
          <p className="rounded-xl border border-rule bg-card p-5 text-sm text-ink/70">
            No published quiz is assigned to you yet.
          </p>
        ) : (
          quizzes.map((quiz) => {
            const canStart = quiz.availability === 'available' || quiz.availability === 'in_progress'
            return (
              <article key={quiz.id} className="rounded-xl border border-rule bg-card p-5">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <p className="text-xs uppercase tracking-wide text-sea">{quiz.subject_code}</p>
                    <h2 className="font-semibold">{quiz.title}</h2>
                    <p className="mt-2 text-sm text-ink/70">
                      {quiz.question_count} questions · {quiz.duration_minutes} minutes · {quiz.total_marks} marks
                    </p>
                    <p className="mt-1 text-sm text-ink/70">
                      {quiz.start_mode === 'manual' && !quiz.starts_at
                        ? `Faculty start · ${quiz.duration_minutes} minutes`
                        : `${formatWhen(quiz.starts_at)} · ${quiz.duration_minutes} minutes`}
                    </p>
                  </div>
                  {canStart ? (
                    <button
                      type="button"
                      disabled={busyId === quiz.id}
                      onClick={() => handleStart(quiz)}
                      className="rounded bg-sea px-4 py-2 text-sm font-semibold text-card disabled:opacity-60"
                    >
                      {quiz.availability === 'in_progress' ? 'Resume quiz' : 'Start quiz'}
                    </button>
                  ) : quiz.results_published && quiz.attempt_id ? (
                    <Link
                      to={`/student/results/${quiz.attempt_id}`}
                      className="rounded bg-sea px-4 py-2 text-sm font-semibold text-card"
                    >
                      View result
                    </Link>
                  ) : (
                    <p className="text-sm capitalize text-ink/60">
                      {quiz.availability.replace('_', ' ')}
                      {quiz.availability === 'submitted' ? ' · Results not published yet' : ''}
                    </p>
                  )}
                </div>
              </article>
            )
          })
        )}
      </div>
    </DashboardLayout>
  )
}
