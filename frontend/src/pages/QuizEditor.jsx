import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import DashboardLayout from '../components/DashboardLayout'
import QuestionForm from '../components/QuestionForm'
import { useAuth } from '../context/AuthContext'
import api, { ensureCsrf, getErrorMessage } from '../services/api'

function toLocalInput(value) {
  if (!value) {
    return ''
  }
  const date = new Date(value)
  const pad = (number) => String(number).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`
}

function defaultWindow() {
  const start = new Date()
  start.setMinutes(start.getMinutes() + 30)
  start.setSeconds(0, 0)
  const end = new Date(start.getTime() + 2 * 60 * 60 * 1000)
  return {
    starts_at: toLocalInput(start),
    ends_at: toLocalInput(end),
  }
}

export default function QuizEditor() {
  const { user } = useAuth()
  const { quizId } = useParams()
  const navigate = useNavigate()
  const isAdmin = user.role === 'admin'
  const isEdit = Boolean(quizId)
  const basePath = isAdmin ? '/admin/quizzes' : '/faculty/quizzes'
  const windowDefaults = useMemo(() => defaultWindow(), [])

  const [subjects, setSubjects] = useState([])
  const [programs, setPrograms] = useState([])
  const [semesters, setSemesters] = useState([])
  const [students, setStudents] = useState([])
  const [questions, setQuestions] = useState([])
  const [form, setForm] = useState({
    title: '',
    subject_id: '',
    instructions: '',
    duration_minutes: 30,
    start_mode: 'scheduled',
    starts_at: windowDefaults.starts_at,
    status: 'draft',
    shuffle_questions: true,
    question_ids: [],
    class_program_id: '',
    class_semester_id: '',
    class_assignments: [],
    student_ids: [],
  })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [addingQuestion, setAddingQuestion] = useState(false)
  const [questionBusy, setQuestionBusy] = useState(false)

  const programSemesters = semesters.filter(
    (semester) => String(semester.program_id) === String(form.class_program_id),
  )

  async function loadOptions(subjectId) {
    const response = await api.get('/quizzes/options/', {
      params: subjectId ? { subject: subjectId } : {},
    })
    setSubjects(response.data.subjects)
    setPrograms(response.data.programs)
    setSemesters(response.data.semesters)
    setStudents(response.data.students)
    setQuestions(response.data.questions)
    return response.data
  }

  useEffect(() => {
    async function load() {
      if (isEdit) {
        const quizResponse = await api.get(`/quizzes/${quizId}/`)
        const quiz = quizResponse.data.quiz
        const options = await loadOptions(quiz.subject_id)
        const firstClass = quiz.class_assignments[0]
        setForm({
          title: quiz.title,
          subject_id: String(quiz.subject_id),
          instructions: quiz.instructions,
          duration_minutes: quiz.duration_minutes,
          start_mode: quiz.start_mode || 'scheduled',
          starts_at: toLocalInput(quiz.starts_at) || windowDefaults.starts_at,
          status: quiz.status,
          shuffle_questions: quiz.shuffle_questions,
          question_ids: quiz.question_ids,
          class_program_id: firstClass ? String(firstClass.program_id) : String(options.subjects[0]?.program_id || ''),
          class_semester_id: firstClass ? String(firstClass.semester_id) : '',
          class_assignments: quiz.class_assignments,
          student_ids: quiz.student_ids,
        })
        return
      }
      const options = await loadOptions()
      const firstSubject = options.subjects[0]
      if (firstSubject) {
        await loadOptions(firstSubject.id)
        setForm((current) => ({
          ...current,
          subject_id: String(firstSubject.id),
          class_program_id: String(firstSubject.program_id),
          class_semester_id: String(firstSubject.semester_id),
        }))
      }
    }

    load().catch((err) => {
      setError(getErrorMessage(err, 'Could not load the quiz form.'))
    })
  }, [isEdit, quizId])

  async function handleSubjectChange(subjectId) {
    setForm((current) => ({
      ...current,
      subject_id: subjectId,
      question_ids: [],
    }))
    try {
      await loadOptions(subjectId)
    } catch (err) {
      setError(getErrorMessage(err, 'Could not load questions for this subject.'))
    }
  }

  function toggleQuestion(questionId) {
    setForm((current) => {
      const selected = current.question_ids.includes(questionId)
      return {
        ...current,
        question_ids: selected
          ? current.question_ids.filter((id) => id !== questionId)
          : [...current.question_ids, questionId],
      }
    })
  }

  function addClassAssignment() {
    const programId = Number(form.class_program_id)
    const semesterId = Number(form.class_semester_id)
    if (!programId || !semesterId) {
      setError('Choose a program and semester to assign the class.')
      return
    }
    const exists = form.class_assignments.some(
      (item) => item.program_id === programId && item.semester_id === semesterId,
    )
    if (exists) {
      return
    }
    const program = programs.find((item) => item.id === programId)
    const semester = semesters.find((item) => item.id === semesterId)
    setError('')
    setForm((current) => ({
      ...current,
      class_assignments: [
        ...current.class_assignments,
        {
          program_id: programId,
          program_code: program?.code || '',
          semester_id: semesterId,
          semester_number: semester?.number || '',
        },
      ],
    }))
  }

  function toggleStudent(studentId) {
    setForm((current) => {
      const selected = current.student_ids.includes(studentId)
      return {
        ...current,
        student_ids: selected
          ? current.student_ids.filter((id) => id !== studentId)
          : [...current.student_ids, studentId],
      }
    })
  }

  async function handleAddQuestion(payload) {
    setQuestionBusy(true)
    setError('')
    try {
      await ensureCsrf()
      const response = await api.post(isAdmin ? '/questions/admin/' : '/questions/', payload)
      await loadOptions(form.subject_id)
      setForm((current) => ({
        ...current,
        question_ids: current.question_ids.includes(response.data.question.id)
          ? current.question_ids
          : [...current.question_ids, response.data.question.id],
      }))
      setAddingQuestion(false)
    } catch (err) {
      setError(getErrorMessage(err, 'Could not add the question.'))
    } finally {
      setQuestionBusy(false)
    }
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    const payload = {
      title: form.title,
      subject_id: Number(form.subject_id),
      instructions: form.instructions,
      duration_minutes: Number(form.duration_minutes),
      start_mode: form.start_mode,
      starts_at: form.start_mode === 'scheduled' ? new Date(form.starts_at).toISOString() : null,
      status: form.status,
      shuffle_questions: form.shuffle_questions,
      question_ids: form.question_ids,
      class_assignments: form.class_assignments.map((item) => ({
        program_id: item.program_id,
        semester_id: item.semester_id,
      })),
      student_ids: form.student_ids,
    }
    try {
      await ensureCsrf()
      if (isEdit) {
        await api.put(`/quizzes/${quizId}/`, payload)
      } else {
        await api.post('/quizzes/', payload)
      }
      navigate(basePath)
    } catch (err) {
      setError(getErrorMessage(err, 'Could not save the quiz.'))
    } finally {
      setBusy(false)
    }
  }

  return (
    <DashboardLayout title={isEdit ? 'Edit quiz' : 'Create quiz'}>
      <section className="rounded-xl border border-rule bg-card p-6">
        <div className="flex items-center justify-between gap-3">
          <h1 className="font-serif text-3xl">{isEdit ? 'Edit quiz' : 'Create quiz'}</h1>
          <Link to={basePath} className="text-sm text-sea underline">
            Back to quizzes
          </Link>
        </div>
        {error && <p className="mt-4 rounded bg-accent/10 px-3 py-2 text-sm text-accent">{error}</p>}

        <form onSubmit={handleSubmit} className="mt-6 grid gap-5">
          <label className="grid gap-1 text-sm">
            Title
            <input
              required
              value={form.title}
              onChange={(event) => setForm({ ...form, title: event.target.value })}
              className="rounded border border-rule px-3 py-2"
            />
          </label>

          <label className="grid gap-1 text-sm">
            Subject
            <select
              required
              value={form.subject_id}
              onChange={(event) => handleSubjectChange(event.target.value)}
              className="rounded border border-rule px-3 py-2"
            >
              <option value="">Select subject</option>
              {subjects.map((subject) => (
                <option key={subject.id} value={subject.id}>
                  {subject.code} — {subject.name}
                </option>
              ))}
            </select>
          </label>

          <fieldset className="rounded border border-rule p-4">
            <legend className="px-1 text-sm font-semibold">How the quiz starts</legend>
            <label className="mt-2 flex items-center gap-2 text-sm">
              <input
                type="radio"
                name="start_mode"
                checked={form.start_mode === 'manual'}
                onChange={() => setForm({ ...form, start_mode: 'manual' })}
              />
              Faculty starts the quiz with a button when ready
            </label>
            <label className="mt-2 flex items-center gap-2 text-sm">
              <input
                type="radio"
                name="start_mode"
                checked={form.start_mode === 'scheduled'}
                onChange={() => setForm({ ...form, start_mode: 'scheduled' })}
              />
              Timing is preset
            </label>
          </fieldset>

          <div className="grid gap-4 md:grid-cols-2">
            <label className="grid gap-1 text-sm">
              Duration (minutes)
              <input
                type="number"
                min="1"
                max="600"
                required
                value={form.duration_minutes}
                onChange={(event) => setForm({ ...form, duration_minutes: event.target.value })}
                className="rounded border border-rule px-3 py-2"
              />
            </label>
            {form.start_mode === 'scheduled' && (
              <label className="grid gap-1 text-sm">
                Starts at
                <input
                  type="datetime-local"
                  required
                  value={form.starts_at}
                  onChange={(event) => setForm({ ...form, starts_at: event.target.value })}
                  className="rounded border border-rule px-3 py-2"
                />
              </label>
            )}
          </div>

          <label className="grid gap-1 text-sm">
            Instructions
            <textarea
              rows="3"
              value={form.instructions}
              onChange={(event) => setForm({ ...form, instructions: event.target.value })}
              className="rounded border border-rule px-3 py-2"
            />
          </label>

          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={form.shuffle_questions}
              onChange={(event) => setForm({ ...form, shuffle_questions: event.target.checked })}
            />
            Shuffle questions for each student
          </label>

          <fieldset className="rounded border border-rule p-4">
            <legend className="px-1 text-sm font-semibold">Questions</legend>
            <div className="mb-3 flex items-center justify-between gap-3">
              <p className="text-sm text-ink/70">
                Select the questions for this quiz. You can also add a new question.
              </p>
              <button
                type="button"
                onClick={() => setAddingQuestion((current) => !current)}
                className="rounded border border-sea px-3 py-1.5 text-sm font-semibold text-sea"
              >
                {addingQuestion ? 'Cancel' : 'Add question'}
              </button>
            </div>
            {questions.length === 0 ? (
              <p className="text-sm text-ink/70">
                No questions are available for this subject yet. Add a question below.
              </p>
            ) : (
              <div className="grid gap-2">
                {questions.map((question) => (
                  <label key={question.id} className="flex items-start gap-2 text-sm">
                    <input
                      type="checkbox"
                      checked={form.question_ids.includes(question.id)}
                      onChange={() => toggleQuestion(question.id)}
                    />
                    <span>
                      {question.question_text}
                      <span className="ml-2 text-xs text-ink/60">
                        {question.difficulty} · {question.marks} mark{question.marks === 1 ? '' : 's'}
                      </span>
                    </span>
                  </label>
                ))}
              </div>
            )}
          </fieldset>

          <fieldset className="rounded border border-rule p-4">
            <legend className="px-1 text-sm font-semibold">Assign whole class</legend>
            <p className="mb-3 text-sm text-ink/70">
              Choose the batch for this quiz. A reused quiz starts with no batch, so the earlier batch keeps its own results.
            </p>
            <div className="grid gap-3 md:grid-cols-[1fr_1fr_auto]">
              <select
                value={form.class_program_id}
                onChange={(event) => setForm({
                  ...form,
                  class_program_id: event.target.value,
                  class_semester_id: '',
                })}
                className="rounded border border-rule px-3 py-2 text-sm"
              >
                <option value="">Program</option>
                {programs.map((program) => (
                  <option key={program.id} value={program.id}>
                    {program.department_code ? `${program.department_code} · ` : ''}{program.code} — {program.name}
                  </option>
                ))}
              </select>
              <select
                value={form.class_semester_id}
                onChange={(event) => setForm({ ...form, class_semester_id: event.target.value })}
                className="rounded border border-rule px-3 py-2 text-sm"
              >
                <option value="">Semester</option>
                {programSemesters.map((semester) => (
                  <option key={semester.id} value={semester.id}>
                    Semester {semester.number}
                  </option>
                ))}
              </select>
              <button
                type="button"
                onClick={addClassAssignment}
                className="rounded border border-sea px-3 py-2 text-sm text-sea"
              >
                Add class
              </button>
            </div>
            <ul className="mt-3 grid gap-2 text-sm">
              {form.class_assignments.map((item) => (
                <li key={`${item.program_id}-${item.semester_id}`} className="flex items-center justify-between">
                  <span>
                    {item.program_code} · Semester {item.semester_number}
                  </span>
                  <button
                    type="button"
                    className="text-accent underline"
                    onClick={() => setForm({
                      ...form,
                      class_assignments: form.class_assignments.filter(
                        (entry) => !(entry.program_id === item.program_id && entry.semester_id === item.semester_id),
                      ),
                    })}
                  >
                    Remove
                  </button>
                </li>
              ))}
            </ul>
          </fieldset>

          <fieldset className="rounded border border-rule p-4">
            <legend className="px-1 text-sm font-semibold">Assign individual students</legend>
            {students.length === 0 ? (
              <p className="text-sm text-ink/70">No students are registered yet.</p>
            ) : (
              <div className="grid max-h-48 gap-2 overflow-auto">
                {students.map((student) => (
                  <label key={student.id} className="flex items-center gap-2 text-sm">
                    <input
                      type="checkbox"
                      checked={form.student_ids.includes(student.id)}
                      onChange={() => toggleStudent(student.id)}
                    />
                    {student.roll_no} — {student.full_name}
                  </label>
                ))}
              </div>
            )}
          </fieldset>

          <label className="grid gap-1 text-sm">
            Status
            <select
              value={form.status}
              onChange={(event) => setForm({ ...form, status: event.target.value })}
              className="rounded border border-rule px-3 py-2"
            >
              <option value="draft">Draft</option>
              <option value="published">Published</option>
              {isEdit && <option value="closed">Closed</option>}
            </select>
          </label>

          <button
            type="submit"
            disabled={busy}
            className="w-fit rounded bg-sea px-4 py-2 font-semibold text-card disabled:opacity-60"
          >
            {busy ? 'Saving…' : isEdit ? 'Save quiz' : 'Create quiz'}
          </button>
        </form>
        {addingQuestion && form.subject_id && (
          <div className="mt-6">
            <h2 className="mb-3 font-serif text-2xl">Add question</h2>
            <QuestionForm
              subjects={subjects.filter((subject) => String(subject.id) === String(form.subject_id))}
              submitLabel="Save question"
              onSubmit={handleAddQuestion}
              busy={questionBusy}
            />
          </div>
        )}
      </section>
    </DashboardLayout>
  )
}
