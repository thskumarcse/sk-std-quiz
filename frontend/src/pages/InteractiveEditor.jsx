import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import DashboardLayout from '../components/DashboardLayout'
import { useAuth } from '../context/AuthContext'
import api, { ensureCsrf, getErrorMessage } from '../services/api'

function optionLabel(index) {
  let label = ''
  let number = index + 1
  while (number > 0) {
    const remainder = (number - 1) % 26
    label = String.fromCharCode(65 + remainder) + label
    number = Math.floor((number - 1) / 26)
  }
  return label
}

function emptyQuestion() {
  return {
    question_text: '',
    answer_view: '',
    options: [
      { option_text: '' },
      { option_text: '' },
    ],
  }
}

export default function InteractiveEditor() {
  const { user } = useAuth()
  const { quizId } = useParams()
  const navigate = useNavigate()
  const isEdit = Boolean(quizId)
  const basePath = user.role === 'admin' ? '/admin/interactive' : '/faculty/interactive'
  const [title, setTitle] = useState('')
  const [questions, setQuestions] = useState([emptyQuestion()])
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (!isEdit) {
      return
    }
    api.get(`/interactive/${quizId}/`)
      .then((response) => {
        const quiz = response.data.quiz
        setTitle(quiz.title)
        setQuestions(quiz.questions.map((question) => ({
          question_text: question.question_text,
          answer_view: question.answer_view || '',
          options: question.options.map((option) => ({
            option_text: option.option_text,
          })),
        })))
      })
      .catch((err) => setError(getErrorMessage(err, 'Could not load the interactive quiz.')))
  }, [isEdit, quizId])

  function updateQuestion(index, patch) {
    setQuestions((current) => current.map((question, itemIndex) => (
      itemIndex === index ? { ...question, ...patch } : question
    )))
  }

  function updateOption(questionIndex, optionIndex, optionText) {
    setQuestions((current) => current.map((question, itemIndex) => {
      if (itemIndex !== questionIndex) {
        return question
      }
      return {
        ...question,
        options: question.options.map((option, choiceIndex) => (
          choiceIndex === optionIndex ? { ...option, option_text: optionText } : option
        )),
      }
    }))
  }

  function addOption(questionIndex) {
    setQuestions((current) => current.map((question, itemIndex) => {
      if (itemIndex !== questionIndex) {
        return question
      }
      return { ...question, options: [...question.options, { option_text: '' }] }
    }))
  }

  function removeOption(questionIndex, optionIndex) {
    setQuestions((current) => current.map((question, itemIndex) => {
      if (itemIndex !== questionIndex || question.options.length <= 2) {
        return question
      }
      return {
        ...question,
        options: question.options.filter((_, index) => index !== optionIndex),
      }
    }))
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      await ensureCsrf()
      const payload = { title, questions }
      const response = isEdit
        ? await api.put(`/interactive/${quizId}/`, payload)
        : await api.post('/interactive/', payload)
      navigate(`${basePath}/${response.data.quiz.id}/present`)
    } catch (err) {
      setError(getErrorMessage(err, 'Could not save the interactive quiz.'))
    } finally {
      setBusy(false)
    }
  }

  return (
    <DashboardLayout title="Interactive Quiz">
      <section className="rounded-xl border border-rule bg-card p-6">
        <Link to={basePath} className="text-sm text-sea underline">Back to interactive quizzes</Link>
        <h1 className="mt-3 font-serif text-3xl">{isEdit ? 'Edit interactive quiz' : 'Create interactive quiz'}</h1>
        {error && <p className="mt-4 rounded bg-accent/10 px-3 py-2 text-sm text-accent">{error}</p>}
        <form onSubmit={handleSubmit} className="mt-6 grid gap-6">
          <label className="grid gap-1 text-sm">
            Title
            <input
              required
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              className="rounded border border-rule px-3 py-2"
            />
          </label>
          {questions.map((question, questionIndex) => (
            <fieldset key={questionIndex} className="rounded border border-rule p-4">
              <legend className="px-1 text-sm font-semibold">Question {questionIndex + 1}</legend>
              <textarea
                required
                rows="2"
                value={question.question_text}
                onChange={(event) => updateQuestion(questionIndex, { question_text: event.target.value })}
                className="mt-2 w-full rounded border border-rule px-3 py-2"
                placeholder="Question"
              />
              <label className="mt-3 grid gap-1 text-sm">
                Answer or your view (optional)
                <textarea
                  rows="2"
                  value={question.answer_view}
                  onChange={(event) => updateQuestion(questionIndex, { answer_view: event.target.value })}
                  className="w-full rounded border border-rule px-3 py-2"
                  placeholder="Shown only when you choose to reveal it"
                />
              </label>
              <div className="mt-3 grid gap-2">
                {question.options.map((option, optionIndex) => (
                  <label key={optionIndex} className="flex items-center gap-2 text-sm">
                    <span className="w-8 font-semibold">{optionLabel(optionIndex)}</span>
                    <input
                      required
                      value={option.option_text}
                      onChange={(event) => updateOption(questionIndex, optionIndex, event.target.value)}
                      className="flex-1 rounded border border-rule px-3 py-2"
                      placeholder={`Option ${optionLabel(optionIndex)}`}
                    />
                    {question.options.length > 2 && (
                      <button
                        type="button"
                        onClick={() => removeOption(questionIndex, optionIndex)}
                        className="text-accent underline"
                      >
                        Remove
                      </button>
                    )}
                  </label>
                ))}
              </div>
              <div className="mt-3 flex gap-3">
                <button type="button" onClick={() => addOption(questionIndex)} className="text-sm text-sea underline">
                  Add option
                </button>
                {questions.length > 1 && (
                  <button
                    type="button"
                    onClick={() => setQuestions((current) => current.filter((_, index) => index !== questionIndex))}
                    className="text-sm text-accent underline"
                  >
                    Remove question
                  </button>
                )}
              </div>
            </fieldset>
          ))}
          <button
            type="button"
            onClick={() => setQuestions((current) => [...current, emptyQuestion()])}
            className="w-fit text-sm text-sea underline"
          >
            Add question
          </button>
          <button
            type="submit"
            disabled={busy}
            className="w-fit rounded bg-sea px-4 py-2 font-semibold text-card disabled:opacity-60"
          >
            {busy ? 'Saving…' : 'Save and present'}
          </button>
        </form>
      </section>
    </DashboardLayout>
  )
}
