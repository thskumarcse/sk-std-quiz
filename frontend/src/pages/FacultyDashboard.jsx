import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import DashboardLayout from '../components/DashboardLayout'
import { useAuth } from '../context/AuthContext'
import api, { getErrorMessage } from '../services/api'

export default function FacultyDashboard() {
  const { user } = useAuth()
  const profile = user.profile
  const [subjectCount, setSubjectCount] = useState(0)
  const [questionCount, setQuestionCount] = useState(0)
  const [quizCount, setQuizCount] = useState(0)
  const [error, setError] = useState('')

  useEffect(() => {
    async function load() {
      const [subjectResponse, questionResponse, quizResponse] = await Promise.all([
        api.get('/subjects/'),
        api.get('/questions/'),
        api.get('/quizzes/'),
      ])
      setSubjectCount(subjectResponse.data.subjects.length)
      setQuestionCount(questionResponse.data.questions.length)
      setQuizCount(quizResponse.data.quizzes.length)
    }

    load().catch((err) => {
      setError(getErrorMessage(err, 'Could not load faculty summary.'))
    })
  }, [])

  return (
    <DashboardLayout title="Faculty dashboard">
      <section className="rounded-xl border border-rule bg-card p-6">
        <h1 className="font-serif text-3xl">Welcome, {user.full_name}</h1>
        <p className="mt-2 text-ink/70">
          Employee ID {profile?.emp_id} · {profile?.school?.name} · {profile?.department?.name}
        </p>
        {error && <p className="mt-4 text-sm text-accent">{error}</p>}
      </section>

      <div className="mt-6 grid gap-4 md:grid-cols-3">
        <article className="rounded-xl border border-rule bg-card p-5">
          <h2 className="font-semibold">Questions</h2>
          <p className="mt-2 text-sm text-ink/70">
            {questionCount} question{questionCount === 1 ? '' : 's'} across {subjectCount} subject{subjectCount === 1 ? '' : 's'}.
          </p>
          <Link to="/faculty/questions" className="mt-4 inline-block text-sm text-sea underline">
            Open questions
          </Link>
        </article>
        <article className="rounded-xl border border-rule bg-card p-5">
          <h2 className="font-semibold">Quizzes</h2>
          <p className="mt-2 text-sm text-ink/70">
            {quizCount} quiz{quizCount === 1 ? '' : 'zes'} created.
          </p>
          <div className="mt-4 flex gap-3">
            <Link to="/faculty/quizzes" className="text-sm text-sea underline">
              Open quizzes
            </Link>
            <Link to="/faculty/quizzes/new" className="text-sm text-sea underline">
              Create quiz
            </Link>
          </div>
        </article>
        <article className="rounded-xl border border-rule bg-card p-5">
          <h2 className="font-semibold">Results</h2>
          <p className="mt-2 text-sm text-ink/70">Review submissions and publish marks.</p>
          <Link to="/faculty/quizzes" className="mt-4 inline-block text-sm text-sea underline">
            View results
          </Link>
        </article>
      </div>
    </DashboardLayout>
  )
}
