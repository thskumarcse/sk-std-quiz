import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import DashboardLayout from '../components/DashboardLayout'
import { useAuth } from '../context/AuthContext'
import api, { ensureCsrf, getErrorMessage } from '../services/api'

function formatWhen(value) {
  return value ? new Date(value).toLocaleString() : 'Waiting for faculty to start'
}

function QuizCard({ quiz, onStart, busyId }) {
  const canStart = quiz.availability === 'available' || quiz.availability === 'in_progress'
  return (
    <article className="rounded-xl border border-rule bg-card p-5">
      <p className="text-xs uppercase tracking-wide text-sea">{quiz.subject_code}</p>
      <h2 className="mt-1 font-semibold">{quiz.title}</h2>
      <p className="mt-2 text-sm text-ink/70">
        {quiz.question_count} question{quiz.question_count === 1 ? '' : 's'} · {quiz.duration_minutes} minutes
      </p>
      <p className="mt-1 text-sm text-ink/70">
        {formatWhen(quiz.starts_at)} to {formatWhen(quiz.ends_at)}
      </p>
      {quiz.instructions && (
        <p className="mt-2 text-sm text-ink/70">{quiz.instructions}</p>
      )}
      {canStart ? (
        <button
          type="button"
          disabled={busyId === quiz.id}
          onClick={() => onStart(quiz)}
          className="mt-4 rounded bg-sea px-4 py-2 text-sm font-semibold text-card disabled:opacity-60"
        >
          {quiz.availability === 'in_progress' ? 'Resume quiz' : 'Start quiz'}
        </button>
      ) : (
        <p className="mt-4 text-sm capitalize text-ink/60">{quiz.availability.replace('_', ' ')}</p>
      )}
    </article>
  )
}

export default function StudentDashboard() {
  const { user } = useAuth()
  const profile = user.profile
  const [quizzes, setQuizzes] = useState([])
  const [error, setError] = useState('')
  const [busyId, setBusyId] = useState(null)

  async function loadQuizzes() {
    const response = await api.get('/student/quizzes/')
    setQuizzes(response.data.quizzes)
  }

  useEffect(() => {
    loadQuizzes().catch((err) => {
      setError(getErrorMessage(err, 'Could not load quizzes.'))
    })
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

  const available = quizzes.filter((quiz) => ['available', 'in_progress'].includes(quiz.availability))
  const upcoming = quizzes.filter((quiz) => ['upcoming', 'waiting'].includes(quiz.availability))
  const completed = quizzes.filter((quiz) => ['submitted', 'closed'].includes(quiz.availability))

  return (
    <DashboardLayout title="Student dashboard">
      <section className="rounded-xl border border-rule bg-card p-6">
        <h1 className="font-serif text-3xl">Welcome, {user.full_name}</h1>
        <p className="mt-2 text-ink/70">
          Roll number {profile?.roll_no} · {profile?.school?.name} · {profile?.department?.name} · {profile?.program?.name} · Semester {profile?.semester}
        </p>
        {error && <p className="mt-4 rounded bg-accent/10 px-3 py-2 text-sm text-accent">{error}</p>}
      </section>

      <section className="mt-6">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="font-serif text-2xl">Available quizzes</h2>
          <Link to="/student/quizzes" className="text-sm text-sea underline">
            View all quizzes
          </Link>
        </div>
        {available.length === 0 ? (
          <p className="rounded-xl border border-rule bg-card p-5 text-sm text-ink/70">
            No quiz is open for you right now.
          </p>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {available.map((quiz) => (
              <QuizCard key={quiz.id} quiz={quiz} onStart={handleStart} busyId={busyId} />
            ))}
          </div>
        )}
      </section>

      <div className="mt-6 grid gap-4 md:grid-cols-2">
        <section className="rounded-xl border border-rule bg-card p-5">
          <h2 className="font-semibold">Upcoming quizzes</h2>
          {upcoming.length === 0 ? (
            <p className="mt-2 text-sm text-ink/70">No upcoming quizzes.</p>
          ) : (
            <ul className="mt-3 grid gap-2 text-sm">
              {upcoming.map((quiz) => (
                <li key={quiz.id}>
                  {quiz.title} · {quiz.availability === 'waiting' ? 'Waiting for faculty to start' : formatWhen(quiz.starts_at)}
                </li>
              ))}
            </ul>
          )}
        </section>
        <section className="rounded-xl border border-rule bg-card p-5">
          <h2 className="font-semibold">Completed quizzes</h2>
          {completed.length === 0 ? (
            <p className="mt-2 text-sm text-ink/70">Submitted and closed quizzes will appear here.</p>
          ) : (
            <ul className="mt-3 grid gap-2 text-sm">
              {completed.map((quiz) => (
                <li key={quiz.id}>
                  {quiz.title} · {quiz.availability}
                  {quiz.results_published && quiz.score !== null && (
                    <>
                      {' '}· {quiz.score}/{quiz.max_score} ({quiz.percentage}%)
                      {' '}
                      <Link to={`/student/results/${quiz.attempt_id}`} className="text-sea underline">
                        Review
                      </Link>
                    </>
                  )}
                  {quiz.availability === 'submitted' && !quiz.results_published && (
                    <span> · Results not published yet</span>
                  )}
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </DashboardLayout>
  )
}
