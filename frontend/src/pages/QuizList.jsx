import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import DashboardLayout from '../components/DashboardLayout'
import { useAuth } from '../context/AuthContext'
import api, { ensureCsrf, getErrorMessage } from '../services/api'

function formatWhen(value) {
  return new Date(value).toLocaleString()
}

export default function QuizList() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const isAdmin = user.role === 'admin'
  const basePath = isAdmin ? '/admin/quizzes' : '/faculty/quizzes'
  const [quizzes, setQuizzes] = useState([])
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  async function loadQuizzes() {
    const response = await api.get('/quizzes/')
    setQuizzes(response.data.quizzes)
  }

  useEffect(() => {
    loadQuizzes().catch((err) => {
      setError(getErrorMessage(err, 'Could not load quizzes.'))
    })
  }, [])

  async function handleDelete(quiz) {
    if (!window.confirm(`Delete quiz "${quiz.title}"?`)) {
      return
    }
    setError('')
    setMessage('')
    try {
      await ensureCsrf()
      await api.delete(`/quizzes/${quiz.id}/`)
      setMessage('Quiz deleted.')
      await loadQuizzes()
    } catch (err) {
      setError(getErrorMessage(err, 'Could not delete the quiz.'))
    }
  }

  async function handleStartQuiz(quiz) {
    if (!window.confirm(`Start "${quiz.title}" now? Students will have ${quiz.duration_minutes} minutes.`)) {
      return
    }
    setError('')
    setMessage('')
    try {
      await ensureCsrf()
      await api.post(`/quizzes/${quiz.id}/start/`)
      setMessage('Quiz started. Students can begin now.')
      await loadQuizzes()
    } catch (err) {
      setError(getErrorMessage(err, 'Could not start the quiz.'))
    }
  }

  async function handleReuse(quiz) {
    if (!window.confirm(`Reuse "${quiz.title}" for another batch? A draft copy will be created with the same questions. The original quiz and its results stay unchanged.`)) {
      return
    }
    setError('')
    setMessage('')
    try {
      await ensureCsrf()
      const response = await api.post(`/quizzes/${quiz.id}/reuse/`)
      navigate(`${basePath}/${response.data.quiz.id}/edit`)
    } catch (err) {
      setError(getErrorMessage(err, 'Could not reuse the quiz.'))
    }
  }

  async function handlePublishResults(quiz) {
    if (!window.confirm(`Allow students to see the results for "${quiz.title}"?`)) {
      return
    }
    setError('')
    setMessage('')
    try {
      await ensureCsrf()
      await api.post(`/quizzes/${quiz.id}/publish-results/`)
      setMessage('Students can now see the results for this quiz.')
      await loadQuizzes()
    } catch (err) {
      setError(getErrorMessage(err, 'Could not publish the results.'))
    }
  }

  return (
    <DashboardLayout title="Quizzes">
      <section className="rounded-xl border border-rule bg-card p-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="font-serif text-3xl">Quizzes</h1>
            <p className="mt-2 text-ink/70">
              Create a quiz, choose questions, set the schedule, and assign students. Reuse a quiz to give the same questions to another batch.
            </p>
          </div>
          <Link
            to={`${basePath}/new`}
            className="rounded bg-sea px-4 py-2 font-semibold text-card"
          >
            Create quiz
          </Link>
        </div>
        {error && <p className="mt-4 rounded bg-accent/10 px-3 py-2 text-sm text-accent">{error}</p>}
        {message && <p className="mt-4 rounded bg-sea/10 px-3 py-2 text-sm text-sea">{message}</p>}
      </section>

      <section className="mt-6 overflow-hidden rounded-xl border border-rule bg-card">
        {quizzes.length === 0 ? (
          <p className="p-6 text-sm text-ink/70">
            No quizzes yet. Use Create quiz to assemble the first examination.
          </p>
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="bg-paper text-ink/70">
              <tr>
                <th className="px-4 py-3 font-semibold">Title</th>
                <th className="px-4 py-3 font-semibold">Subject</th>
                <th className="px-4 py-3 font-semibold">Window</th>
                <th className="px-4 py-3 font-semibold">Questions</th>
                <th className="px-4 py-3 font-semibold">Status</th>
                <th className="px-4 py-3 font-semibold">Actions</th>
              </tr>
            </thead>
            <tbody>
              {quizzes.map((quiz) => (
                <tr key={quiz.id} className="border-t border-rule">
                  <td className="px-4 py-3">
                    <p className="font-semibold">{quiz.title}</p>
                    {isAdmin && (
                      <p className="text-xs text-ink/60">{quiz.created_by_name}</p>
                    )}
                  </td>
                  <td className="px-4 py-3">
                    <p>{quiz.subject_code}</p>
                    <p className="text-xs text-ink/60">
                      {quiz.classes?.length ? quiz.classes.join(', ') : 'No batch assigned'}
                    </p>
                  </td>
                  <td className="px-4 py-3">
                    {quiz.start_mode === 'manual' ? (
                      <>
                        <p>Faculty start · {quiz.duration_minutes} min</p>
                        <p className="text-xs text-ink/60">
                          {quiz.started_at ? `Started ${formatWhen(quiz.started_at)}` : 'Not started yet'}
                        </p>
                      </>
                    ) : (
                      <>
                        <p>{quiz.starts_at ? formatWhen(quiz.starts_at) : '—'}</p>
                        <p className="text-xs text-ink/60">{quiz.duration_minutes} minutes</p>
                      </>
                    )}
                  </td>
                  <td className="px-4 py-3">
                    {quiz.question_count} · {quiz.total_marks} marks
                  </td>
                  <td className="px-4 py-3">
                    <p className="capitalize">{quiz.status}</p>
                    <p className="text-xs text-ink/60">
                      {quiz.results_published ? 'Results published' : 'Results hidden'}
                    </p>
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex flex-wrap gap-3">
                      <Link to={`${basePath}/${quiz.id}/edit`} className="text-sea underline">
                        Edit
                      </Link>
                      <button
                        type="button"
                        onClick={() => handleReuse(quiz)}
                        className="text-sea underline"
                      >
                        Reuse
                      </button>
                      {quiz.status === 'published' && quiz.start_mode === 'manual' && !quiz.started_at && (
                        <button
                          type="button"
                          onClick={() => handleStartQuiz(quiz)}
                          className="rounded bg-sea px-3 py-1 text-xs font-semibold text-card"
                        >
                          Start quiz
                        </button>
                      )}
                      {quiz.status !== 'draft' && (
                        <Link to={`${basePath}/${quiz.id}/results`} className="text-sea underline">
                          View results
                        </Link>
                      )}
                      {quiz.status !== 'draft' && !quiz.results_published && (
                        <button
                          type="button"
                          onClick={() => handlePublishResults(quiz)}
                          className="rounded bg-sea px-3 py-1 text-xs font-semibold text-card"
                        >
                          Publish results
                        </button>
                      )}
                      <button
                        type="button"
                        onClick={() => handleDelete(quiz)}
                        className="text-accent underline"
                      >
                        Delete
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </DashboardLayout>
  )
}
