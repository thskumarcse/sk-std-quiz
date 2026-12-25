import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import DashboardLayout from '../components/DashboardLayout'
import QuestionForm from '../components/QuestionForm'
import { useAuth } from '../context/AuthContext'
import api, { ensureCsrf, getErrorMessage } from '../services/api'

export default function QuestionEditor() {
  const { user } = useAuth()
  const { questionId } = useParams()
  const navigate = useNavigate()
  const isAdmin = user.role === 'admin'
  const isEdit = Boolean(questionId)
  const listPath = isAdmin ? '/admin/questions' : '/faculty/questions'
  const [subjects, setSubjects] = useState([])
  const [question, setQuestion] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [ready, setReady] = useState(false)

  useEffect(() => {
    async function load() {
      const subjectResponse = await api.get(isAdmin ? '/subjects/admin/' : '/subjects/')
      setSubjects(subjectResponse.data.subjects)
      if (isEdit) {
        const questionResponse = await api.get(
          isAdmin ? `/questions/admin/${questionId}/` : `/questions/${questionId}/`,
        )
        setQuestion(questionResponse.data.question)
      }
      setReady(true)
    }

    load().catch((err) => {
      setError(getErrorMessage(err, 'Could not load the question form.'))
      setReady(true)
    })
  }, [isAdmin, isEdit, questionId])

  async function handleSubmit(payload) {
    setBusy(true)
    setError('')
    try {
      await ensureCsrf()
      if (isEdit) {
        await api.put(
          isAdmin ? `/questions/admin/${questionId}/` : `/questions/${questionId}/`,
          payload,
        )
      } else {
        await api.post(isAdmin ? '/questions/admin/' : '/questions/', payload)
      }
      navigate(listPath)
    } catch (err) {
      setError(getErrorMessage(err, 'Could not save the question.'))
    } finally {
      setBusy(false)
    }
  }

  return (
    <DashboardLayout title={isEdit ? 'Edit question' : 'Add question'}>
      <div className="mb-4">
        <Link to={listPath} className="text-sm text-sea underline">
          Back to questions
        </Link>
        <h1 className="mt-2 font-serif text-3xl">{isEdit ? 'Edit question' : 'Add question'}</h1>
      </div>
      {error && <p className="mb-4 rounded bg-accent/10 px-3 py-2 text-sm text-accent">{error}</p>}
      {ready && subjects.length === 0 && (
        <p className="rounded-xl border border-rule bg-card p-5 text-sm text-accent">
          {isAdmin
            ? 'Add a subject before creating questions.'
            : 'No subjects are assigned to you yet. Ask the administrator to assign a subject.'}
        </p>
      )}
      {ready && subjects.length > 0 && (!isEdit || question) && (
        <QuestionForm
          subjects={subjects}
          initialValue={question}
          submitLabel={isEdit ? 'Save changes' : 'Save question'}
          onSubmit={handleSubmit}
          busy={busy}
        />
      )}
    </DashboardLayout>
  )
}
