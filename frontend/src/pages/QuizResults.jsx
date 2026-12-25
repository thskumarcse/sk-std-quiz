import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import DashboardLayout from '../components/DashboardLayout'
import { useAuth } from '../context/AuthContext'
import api, { downloadFile, ensureCsrf, getErrorMessage } from '../services/api'

function statusLabel(status) {
  if (status === 'submitted') return 'Submitted'
  if (status === 'in_progress') return 'In progress'
  return 'Not attempted'
}

export default function QuizResults() {
  const { user } = useAuth()
  const { quizId } = useParams()
  const isAdmin = user.role === 'admin'
  const basePath = isAdmin ? '/admin/quizzes' : '/faculty/quizzes'
  const [quiz, setQuiz] = useState(null)
  const [results, setResults] = useState([])
  const [summary, setSummary] = useState(null)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  async function loadResults() {
    const response = await api.get(`/quizzes/${quizId}/results/`)
    setQuiz(response.data.quiz)
    setResults(response.data.results)
    setSummary(response.data.summary)
  }

  useEffect(() => {
    loadResults().catch((err) => {
      setError(getErrorMessage(err, 'Could not load quiz results.'))
    })
  }, [quizId])

  async function handlePublishResults() {
    if (!window.confirm(`Allow students to see the results for "${quiz.title}"?`)) {
      return
    }
    setError('')
    setMessage('')
    try {
      await ensureCsrf()
      await api.post(`/quizzes/${quiz.id}/publish-results/`)
      setMessage('Students can now see the results for this quiz.')
      await loadResults()
    } catch (err) {
      setError(getErrorMessage(err, 'Could not publish the results.'))
    }
  }

  return (
    <DashboardLayout title="Quiz results">
      <section className="rounded-xl border border-rule bg-card p-6">
        <Link to={basePath} className="text-sm text-sea underline">
          Back to quizzes
        </Link>
        {error && <p className="mt-4 rounded bg-accent/10 px-3 py-2 text-sm text-accent">{error}</p>}
        {message && <p className="mt-4 rounded bg-sea/10 px-3 py-2 text-sm text-sea">{message}</p>}
        {quiz && (
          <>
            <h1 className="mt-3 font-serif text-3xl">{quiz.title}</h1>
            <p className="mt-2 text-ink/70">
              {quiz.subject_code} · {quiz.total_marks} marks
              {quiz.results_published ? ' · Results published to students' : ' · Results hidden from students'}
            </p>
            {summary && (
              <p className="mt-2 text-sm text-ink/70">
                {summary.submitted_count} of {summary.assigned_count} students submitted
                {summary.average_percentage !== null ? ` · Average ${summary.average_percentage}%` : ''}
              </p>
            )}
            {quiz.status !== 'draft' && !quiz.results_published && (
              <button
                type="button"
                onClick={handlePublishResults}
                className="mt-4 rounded bg-sea px-4 py-2 text-sm font-semibold text-card"
              >
                Publish results
              </button>
            )}
          </>
        )}
      </section>

      {quiz && (
      <section className="mt-6 rounded-xl border border-rule bg-card p-6">
        <h2 className="font-serif text-2xl">Course file reports</h2>
        <p className="mt-2 text-sm text-ink/70">
          Each report uses the university heading, department, program, semester, and faculty name.
        </p>
        <div className="mt-4 grid gap-4 md:grid-cols-2">
          {[
            ['questions', 'Quiz questions', 'Questions used in the assessment, with the correct option.'],
            ['attendance', 'Student attendance', 'Students who attended, submission time, and a signature column.'],
            ['assessment', 'Assessment record', 'Marks obtained against the maximum marks.'],
          ].map(([name, title, text]) => (
            <article key={name} className="rounded-lg border border-rule p-4">
              <h3 className="font-semibold">{title}</h3>
              <p className="mt-1 text-sm text-ink/70">{text}</p>
              <div className="mt-3 flex gap-3">
                <button
                  type="button"
                  onClick={() => downloadFile(`/quizzes/${quizId}/reports/${name}/excel/`, `${name}.xlsx`).catch((err) => {
                    setError(getErrorMessage(err, 'Could not download the Excel file.'))
                  })}
                  className="rounded border border-sea px-3 py-1.5 text-sm font-semibold text-sea"
                >
                  Excel
                </button>
                <button
                  type="button"
                  onClick={() => downloadFile(`/quizzes/${quizId}/reports/${name}/pdf/`, `${name}.pdf`).catch((err) => {
                    setError(getErrorMessage(err, 'Could not download the PDF.'))
                  })}
                  className="rounded border border-sea px-3 py-1.5 text-sm font-semibold text-sea"
                >
                  PDF
                </button>
              </div>
            </article>
          ))}
        </div>
      </section>
      )}

      <section className="mt-6 overflow-hidden rounded-xl border border-rule bg-card">
        {results.length === 0 ? (
          <p className="p-6 text-sm text-ink/70">No students are assigned to this quiz.</p>
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="bg-paper text-ink/70">
              <tr>
                <th className="px-4 py-3 font-semibold">Roll number</th>
                <th className="px-4 py-3 font-semibold">Student</th>
                <th className="px-4 py-3 font-semibold">Class</th>
                <th className="px-4 py-3 font-semibold">Status</th>
                <th className="px-4 py-3 font-semibold">Score</th>
                <th className="px-4 py-3 font-semibold">Percentage</th>
              </tr>
            </thead>
            <tbody>
              {results.map((row) => (
                <tr key={row.student_id} className="border-t border-rule">
                  <td className="px-4 py-3">{row.roll_no}</td>
                  <td className="px-4 py-3">{row.full_name}</td>
                  <td className="px-4 py-3">
                    {row.program_code} · Semester {row.semester_number}
                  </td>
                  <td className="px-4 py-3">{statusLabel(row.status)}</td>
                  <td className="px-4 py-3">
                    {row.score === null ? '—' : `${row.score} / ${row.max_score}`}
                  </td>
                  <td className="px-4 py-3">
                    {row.percentage === null ? '—' : `${row.percentage}%`}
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
