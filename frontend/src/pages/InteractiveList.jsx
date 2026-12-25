import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import DashboardLayout from '../components/DashboardLayout'
import { useAuth } from '../context/AuthContext'
import api, { ensureCsrf, getErrorMessage } from '../services/api'

export default function InteractiveList() {
  const { user } = useAuth()
  const basePath = user.role === 'admin' ? '/admin/interactive' : '/faculty/interactive'
  const [quizzes, setQuizzes] = useState([])
  const [error, setError] = useState('')

  async function loadQuizzes() {
    const response = await api.get('/interactive/')
    setQuizzes(response.data.quizzes)
  }

  useEffect(() => {
    loadQuizzes().catch((err) => {
      setError(getErrorMessage(err, 'Could not load interactive quizzes.'))
    })
  }, [])

  async function handleDelete(quiz) {
    if (!window.confirm(`Delete interactive quiz "${quiz.title}"?`)) {
      return
    }
    setError('')
    try {
      await ensureCsrf()
      await api.delete(`/interactive/${quiz.id}/`)
      await loadQuizzes()
    } catch (err) {
      setError(getErrorMessage(err, 'Could not delete the interactive quiz.'))
    }
  }

  return (
    <DashboardLayout title="Interactive Quiz">
      <section className="rounded-xl border border-rule bg-card p-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="font-serif text-3xl">Interactive Quiz</h1>
            <p className="mt-2 text-ink/70">
              Run a live classroom quiz. Project the QR code, and anyone who opens it can answer.
            </p>
          </div>
          <Link to={`${basePath}/new`} className="rounded bg-sea px-4 py-2 font-semibold text-card">
            Create interactive quiz
          </Link>
        </div>
        {error && <p className="mt-4 rounded bg-accent/10 px-3 py-2 text-sm text-accent">{error}</p>}
      </section>

      <section className="mt-6 overflow-hidden rounded-xl border border-rule bg-card">
        {quizzes.length === 0 ? (
          <p className="p-6 text-sm text-ink/70">No interactive quizzes yet.</p>
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="bg-paper text-ink/70">
              <tr>
                <th className="px-4 py-3 font-semibold">Title</th>
                <th className="px-4 py-3 font-semibold">Code</th>
                <th className="px-4 py-3 font-semibold">Questions</th>
                <th className="px-4 py-3 font-semibold">Status</th>
                <th className="px-4 py-3 font-semibold">Actions</th>
              </tr>
            </thead>
            <tbody>
              {quizzes.map((quiz) => (
                <tr key={quiz.id} className="border-t border-rule">
                  <td className="px-4 py-3 font-semibold">{quiz.title}</td>
                  <td className="px-4 py-3">{quiz.join_code}</td>
                  <td className="px-4 py-3">{quiz.question_count}</td>
                  <td className="px-4 py-3 capitalize">{quiz.status}</td>
                  <td className="px-4 py-3">
                    <div className="flex flex-wrap gap-3">
                      <Link to={`${basePath}/${quiz.id}/present`} className="text-sea underline">
                        Present
                      </Link>
                      {quiz.status !== 'live' && (
                        <Link to={`${basePath}/${quiz.id}/edit`} className="text-sea underline">
                          Edit
                        </Link>
                      )}
                      <button type="button" onClick={() => handleDelete(quiz)} className="text-accent underline">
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
