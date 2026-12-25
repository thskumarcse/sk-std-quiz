import { useEffect, useMemo, useState } from 'react'
import api, { ensureCsrf, getErrorMessage } from '../services/api'

export function semestersFor(programs, programId) {
  return programs.find((program) => String(program.id) === String(programId))?.semesters || []
}

export default function useAdminData() {
  const [users, setUsers] = useState([])
  const [schools, setSchools] = useState([])
  const [departments, setDepartments] = useState([])
  const [programs, setPrograms] = useState([])
  const [subjects, setSubjects] = useState([])
  const [questions, setQuestions] = useState([])
  const [quizzes, setQuizzes] = useState([])
  const [facultyMembers, setFacultyMembers] = useState([])
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  const semesters = useMemo(
    () => programs.flatMap((program) => (
      program.semesters.map((semester) => ({
        ...semester,
        program_name: program.name,
        program_code: program.code,
      }))
    )),
    [programs],
  )

  async function loadData() {
    const [lookupResponse, userResponse, subjectResponse, questionResponse, quizResponse] = await Promise.all([
      api.get('/admin/lookups/'),
      api.get('/admin/users/'),
      api.get('/subjects/admin/'),
      api.get('/questions/admin/'),
      api.get('/quizzes/'),
    ])
    setSchools(lookupResponse.data.schools)
    setDepartments(lookupResponse.data.departments)
    setPrograms(lookupResponse.data.programs)
    setUsers(userResponse.data.users)
    setSubjects(subjectResponse.data.subjects)
    setQuestions(questionResponse.data.questions)
    setQuizzes(quizResponse.data.quizzes)
    setFacultyMembers(subjectResponse.data.faculty)
    setLoading(false)
  }

  useEffect(() => {
    loadData().catch((err) => {
      setError(getErrorMessage(err, 'Could not load administrator data.'))
      setLoading(false)
    })
  }, [])

  async function submit(path, payload, successMessage) {
    setError('')
    setMessage('')
    try {
      await ensureCsrf()
      await api.post(path, payload)
      setMessage(successMessage)
      await loadData()
      return true
    } catch (err) {
      setError(getErrorMessage(err, 'Could not save the record.'))
      return false
    }
  }

  async function update(path, payload, successMessage) {
    setError('')
    setMessage('')
    try {
      await ensureCsrf()
      await api.patch(path, payload)
      setMessage(successMessage)
      await loadData()
      return true
    } catch (err) {
      setError(getErrorMessage(err, 'Could not update the record.'))
      return false
    }
  }

  async function remove(path, successMessage, confirmMessage) {
    if (!window.confirm(confirmMessage)) {
      return false
    }
    setError('')
    setMessage('')
    try {
      await ensureCsrf()
      await api.delete(path)
      setMessage(successMessage)
      await loadData()
      return true
    } catch (err) {
      setError(getErrorMessage(err, 'Could not delete the record.'))
      return false
    }
  }

  async function resetActivation(userId) {
    setError('')
    setMessage('')
    try {
      await ensureCsrf()
      await api.post(`/admin/users/${userId}/reset-activation/`)
      setMessage('Activation reset. The user must verify date of birth and set a new password.')
      await loadData()
    } catch (err) {
      setError(getErrorMessage(err, 'Could not reset activation.'))
    }
  }

  return {
    users,
    schools,
    departments,
    programs,
    subjects,
    questions,
    quizzes,
    facultyMembers,
    semesters,
    message,
    error,
    loading,
    setError,
    setMessage,
    submit,
    update,
    remove,
    resetActivation,
    reload: loadData,
  }
}
