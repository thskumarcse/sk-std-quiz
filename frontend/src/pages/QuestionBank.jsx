import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import DashboardLayout from '../components/DashboardLayout'
import { useAuth } from '../context/AuthContext'
import api, { downloadFile, ensureCsrf, getErrorMessage } from '../services/api'

export default function QuestionBank() {
  const { user } = useAuth()
  const isAdmin = user.role === 'admin'
  const [searchParams, setSearchParams] = useSearchParams()
  const [subjects, setSubjects] = useState([])
  const [questions, setQuestions] = useState([])
  const [subject, setSubject] = useState(searchParams.get('subject') || '')
  const [difficulty, setDifficulty] = useState('')
  const [search, setSearch] = useState('')
  const [file, setFile] = useState(null)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const listPath = isAdmin ? '/admin/questions' : '/faculty/questions'
  const questionApi = isAdmin ? '/questions/admin/' : '/questions/'
  const subjectApi = isAdmin ? '/subjects/admin/' : '/subjects/'

  async function loadQuestions() {
    const params = {}
    if (subject) params.subject = subject
    if (difficulty) params.difficulty = difficulty
    if (search.trim()) params.search = search.trim()
    const [subjectResponse, questionResponse] = await Promise.all([
      api.get(subjectApi),
      api.get(questionApi, { params }),
    ])
    setSubjects(subjectResponse.data.subjects)
    setQuestions(questionResponse.data.questions)
  }

  useEffect(() => {
    loadQuestions().catch((err) => {
      setError(getErrorMessage(err, 'Could not load the question bank.'))
    })
  }, [subject, difficulty])

  async function handleSearch(event) {
    event.preventDefault()
    setError('')
    try {
      await loadQuestions()
    } catch (err) {
      setError(getErrorMessage(err, 'Could not search questions.'))
    }
  }

  async function handleDelete(questionId) {
    if (!window.confirm('Delete this question?')) return
    setError('')
    setMessage('')
    try {
      await ensureCsrf()
      await api.delete(`/questions/admin/${questionId}/`)
      setMessage('Question deleted.')
      await loadQuestions()
    } catch (err) {
      setError(getErrorMessage(err, 'Could not delete the question.'))
    }
  }

  async function handleUpload(event) {
    event.preventDefault()
    if (!file) {
      setError('Choose a CSV file to upload.')
      return
    }
    setBusy(true)
    setError('')
    setMessage('')
    try {
      await ensureCsrf()
      const body = new FormData()
      body.append('file', file)
      const response = await api.post('/questions/bulk/', body, {
        headers: { 'Content-Type': undefined },
      })
      setMessage(response.data.detail)
      setFile(null)
      event.target.reset()
      await loadQuestions()
    } catch (err) {
      setError(getErrorMessage(err, 'Could not upload the questions.'))
    } finally {
      setBusy(false)
    }
  }

  return (
    <DashboardLayout title="Questions">
      <section className="rounded-xl border border-rule bg-card p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h1 className="font-serif text-3xl">Questions</h1>
            <p className="mt-2 text-ink/70">
              {isAdmin
                ? 'Add, edit, upload, or delete questions for any subject.'
                : 'Add questions for the subjects assigned to you. Each question needs four options and one correct answer.'}
            </p>
          </div>
          <Link
            to={`${listPath}/new`}
            className="rounded bg-sea px-4 py-2 font-semibold text-card"
          >
            Add question
          </Link>
        </div>
        {message && <p className="mt-4 rounded bg-sea/10 px-3 py-2 text-sm text-sea">{message}</p>}
        {error && <p className="mt-4 rounded bg-accent/10 px-3 py-2 text-sm text-accent">{error}</p>}
        {!isAdmin && subjects.length === 0 && (
          <p className="mt-4 text-sm text-accent">
            No subjects are assigned to you yet. Ask the administrator to assign a subject.
          </p>
        )}
      </section>

      <section className="mt-6 rounded-xl border border-rule bg-card p-5">
        <h2 className="font-semibold">Bulk upload</h2>
        <p className="mt-1 text-sm text-ink/70">
          Download the template, fill one question per row, then upload the CSV file.
        </p>
        <div className="mt-4 flex flex-wrap items-end gap-3">
          <button
            type="button"
            onClick={() => downloadFile('/questions/template/', 'question_upload_template.csv').catch((err) => {
              setError(getErrorMessage(err, 'Could not download the template.'))
            })}
            className="rounded border border-sea px-4 py-2 font-semibold text-sea"
          >
            Download template
          </button>
          <form onSubmit={handleUpload} className="flex flex-wrap items-end gap-3">
            <input
              type="file"
              accept=".csv,text/csv"
              onChange={(event) => setFile(event.target.files?.[0] || null)}
              className="text-sm"
            />
            <button
              type="submit"
              disabled={busy}
              className="rounded bg-sea px-4 py-2 font-semibold text-card disabled:opacity-60"
            >
              Upload questions
            </button>
          </form>
        </div>
      </section>

      <form onSubmit={handleSearch} className="mt-6 grid gap-3 rounded-xl border border-rule bg-card p-4 md:grid-cols-4">
        <select
          className="rounded border border-rule bg-paper px-3 py-2"
          value={subject}
          onChange={(e) => {
            setSubject(e.target.value)
            setSearchParams(e.target.value ? { subject: e.target.value } : {})
          }}
        >
          <option value="">All subjects</option>
          {subjects.map((item) => (
            <option key={item.id} value={item.id}>{item.code}</option>
          ))}
        </select>
        <select className="rounded border border-rule bg-paper px-3 py-2" value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
          <option value="">All difficulties</option>
          <option value="easy">Easy</option>
          <option value="medium">Medium</option>
          <option value="hard">Hard</option>
        </select>
        <input
          className="rounded border border-rule bg-paper px-3 py-2"
          placeholder="Search questions"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <button type="submit" className="rounded border border-sea px-4 py-2 font-semibold text-sea">
          Search
        </button>
      </form>

      <div className="mt-6 space-y-4">
        {questions.map((question) => (
          <article key={question.id} className="rounded-xl border border-rule bg-card p-5">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wide text-sea">
                  {question.subject_code} · {question.difficulty} · {question.marks} mark{question.marks === 1 ? '' : 's'}
                </p>
                <h2 className="mt-2 font-semibold">{question.question_text}</h2>
                {isAdmin && (
                  <p className="mt-1 text-sm text-ink/70">
                    Added by {question.created_by_name} ({question.created_by_username})
                  </p>
                )}
              </div>
              <div className="flex gap-3 text-sm">
                <Link to={`${listPath}/${question.id}/edit`} className="text-sea underline">
                  Edit
                </Link>
                {isAdmin && (
                  <button type="button" onClick={() => handleDelete(question.id)} className="text-accent underline">
                    Delete
                  </button>
                )}
              </div>
            </div>
            <ul className="mt-3 grid gap-1 text-sm md:grid-cols-2">
              {question.options.map((option) => (
                <li key={option.id} className={option.is_correct ? 'font-semibold text-sea' : ''}>
                  {option.label}. {option.option_text}
                  {option.is_correct ? ' · correct' : ''}
                </li>
              ))}
            </ul>
          </article>
        ))}
        {questions.length === 0 && (
          <p className="rounded-xl border border-rule bg-card p-5 text-sm text-ink/70">
            No questions match the current filters.
          </p>
        )}
      </div>
    </DashboardLayout>
  )
}
