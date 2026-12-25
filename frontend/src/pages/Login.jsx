import { useEffect, useMemo, useState } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import api, { ensureCsrf, getErrorMessage } from '../services/api'

const initialForm = {
  loginId: '',
  dateOfBirth: '',
  password: '',
  confirmPassword: '',
}

const emptyRegister = {
  role: 'student',
  loginId: '',
  fullName: '',
  dateOfBirth: '',
  schoolId: '',
  departmentId: '',
  programId: '',
  semesterId: '',
  password: '',
  confirmPassword: '',
}

const fieldClass = 'mt-1 w-full rounded border border-rule bg-paper px-3 py-2 outline-none focus:border-sea'

export default function Login() {
  const { user, loading, setUser } = useAuth()
  const navigate = useNavigate()
  const [step, setStep] = useState('id')
  const [form, setForm] = useState(initialForm)
  const [identity, setIdentity] = useState(null)
  const [activationToken, setActivationToken] = useState('')
  const [resettingPassword, setResettingPassword] = useState(false)
  const [registering, setRegistering] = useState(false)
  const [registerForm, setRegisterForm] = useState(emptyRegister)
  const [options, setOptions] = useState({ schools: [], departments: [], programs: [] })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const departments = useMemo(
    () => options.departments.filter((item) => String(item.school.id) === String(registerForm.schoolId)),
    [options.departments, registerForm.schoolId],
  )
  const programs = useMemo(
    () => options.programs.filter((item) => String(item.department.id) === String(registerForm.departmentId)),
    [options.programs, registerForm.departmentId],
  )
  const semesters = useMemo(
    () => options.programs.find((item) => String(item.id) === String(registerForm.programId))?.semesters || [],
    [options.programs, registerForm.programId],
  )

  useEffect(() => {
    if (!registering) {
      return
    }
    api.get('/auth/register/options/')
      .then((response) => setOptions(response.data))
      .catch((err) => setError(getErrorMessage(err, 'Could not load registration options.')))
  }, [registering])

  if (!loading && user) {
    return <Navigate to={`/${user.role}`} replace />
  }

  function updateField(event) {
    const { name, value } = event.target
    setForm((current) => ({ ...current, [name]: value }))
  }

  async function handleIdentify(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      await ensureCsrf()
      const response = await api.post('/auth/identify/', { login_id: form.loginId })
      setIdentity(response.data)
      setResettingPassword(false)
      if (response.data.next_step === 'activate') {
        setStep('dob')
        return
      }
      if (response.data.next_step === 'activate_without_dob') {
        const activation = await api.post('/auth/begin-activation/', { login_id: response.data.login_id })
        setActivationToken(activation.data.activation_token)
        setStep('set-password')
        return
      }
      setStep('password')
    } catch (err) {
      setError(getErrorMessage(err, 'Could not find that ID.'))
    } finally {
      setBusy(false)
    }
  }

  async function handleDob(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      await ensureCsrf()
      const response = await api.post('/auth/verify-dob/', {
        login_id: identity.login_id,
        date_of_birth: form.dateOfBirth,
      })
      setActivationToken(response.data.activation_token)
      setStep('set-password')
    } catch (err) {
      setError(getErrorMessage(err, 'Date of birth could not be verified.'))
    } finally {
      setBusy(false)
    }
  }

  async function handleSetPassword(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      await ensureCsrf()
      const response = await api.post('/auth/set-password/', {
        activation_token: activationToken,
        password: form.password,
        confirm_password: form.confirmPassword,
      })
      setUser(response.data.user)
      navigate(`/${response.data.user.role}`)
    } catch (err) {
      setError(getErrorMessage(err, 'Could not save the new password.'))
    } finally {
      setBusy(false)
    }
  }

  async function handleLogin(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      await ensureCsrf()
      const response = await api.post('/auth/login/', {
        login_id: identity.login_id,
        password: form.password,
      })
      setUser(response.data.user)
      navigate(`/${response.data.user.role}`)
    } catch (err) {
      setError(getErrorMessage(err, 'Could not sign in.'))
    } finally {
      setBusy(false)
    }
  }

  function goBack() {
    setError('')
    setForm((current) => ({ ...current, password: '', confirmPassword: '', dateOfBirth: '' }))
    setActivationToken('')
    if (step === 'set-password') {
      setStep('dob')
      return
    }
    if (step === 'dob' && resettingPassword) {
      setResettingPassword(false)
      setStep('password')
      return
    }
    setResettingPassword(false)
    setIdentity(null)
    setStep('id')
  }

  function updateRegisterField(event) {
    const { name, value } = event.target
    setRegisterForm((current) => {
      const next = { ...current, [name]: value }
      if (name === 'role' || name === 'schoolId') {
        next.departmentId = ''
        next.programId = ''
        next.semesterId = ''
      }
      if (name === 'departmentId') {
        next.programId = ''
        next.semesterId = ''
      }
      if (name === 'programId') {
        next.semesterId = ''
      }
      return next
    })
  }

  async function handleRegister(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      await ensureCsrf()
      const payload = {
        role: registerForm.role,
        login_id: registerForm.loginId,
        full_name: registerForm.fullName,
        date_of_birth: registerForm.dateOfBirth,
        school_id: Number(registerForm.schoolId),
        department_id: Number(registerForm.departmentId),
        password: registerForm.password,
        confirm_password: registerForm.confirmPassword,
      }
      if (registerForm.role === 'student') {
        payload.program_id = Number(registerForm.programId)
        payload.semester_id = Number(registerForm.semesterId)
      }
      const response = await api.post('/auth/register/', payload)
      setUser(response.data.user)
      navigate(`/${response.data.user.role}`)
    } catch (err) {
      setError(getErrorMessage(err, 'Could not register the account.'))
    } finally {
      setBusy(false)
    }
  }

  function showRegister() {
    setError('')
    setRegistering(true)
    setResettingPassword(false)
    setIdentity(null)
    setStep('id')
    setForm(initialForm)
    setRegisterForm(emptyRegister)
  }

  function showSignIn() {
    setError('')
    setRegistering(false)
    setResettingPassword(false)
    setIdentity(null)
    setStep('id')
    setForm(initialForm)
  }

  function startPasswordReset() {
    if (!identity?.has_date_of_birth) {
      setError('This account has no date of birth on record. Ask the administrator to reset activation.')
      return
    }
    setError('')
    setResettingPassword(true)
    setForm((current) => ({ ...current, password: '', confirmPassword: '', dateOfBirth: '' }))
    setStep('dob')
  }

  return (
    <div className="grid min-h-screen lg:grid-cols-[1.1fr_0.9fr]">
      <section className="hidden bg-ink px-12 py-16 text-card lg:flex lg:flex-col lg:justify-between">
        <div>
          <p className="text-sm uppercase tracking-[0.25em] text-card/60">College examination portal</p>
          <h1 className="mt-6 max-w-lg font-serif text-5xl leading-tight">
            Online MCQ Examination System
          </h1>
          <p className="mt-6 max-w-md text-lg text-card/80">
            Students sign in with roll number, faculty with employee ID, and the
            Anyone can register as a student or faculty member, then sign in with the roll number or employee ID.
          </p>
        </div>
        <p className="text-sm text-card/60">Scheduled examinations · Faculty-controlled results</p>
      </section>

      <section className="flex items-center justify-center px-4 py-10">
        <div className={`w-full rounded-2xl border border-rule bg-card p-8 shadow-sm ${registering ? 'max-w-lg' : 'max-w-md'}`}>
          <p className="text-sm font-semibold uppercase tracking-wider text-sea">
            {registering ? 'Register' : 'Sign in'}
          </p>
          <h2 className="mt-2 font-serif text-3xl">
            {registering && 'Create your account'}
            {!registering && step === 'id' && 'Enter your ID'}
            {step === 'dob' && (resettingPassword ? 'Reset with date of birth' : 'Confirm date of birth')}
            {step === 'password' && 'Enter your password'}
            {step === 'set-password' && (resettingPassword ? 'Choose a new password' : 'Create a new password')}
          </h2>
          {registering && (
            <p className="mt-2 text-sm text-ink/70">
              Students register with a roll number. Faculty register with an employee ID.
            </p>
          )}
          {identity && (
            <p className="mt-2 text-sm text-ink/70">
              {identity.full_name} · {identity.login_id}
            </p>
          )}

          {error && (
            <p className="mt-4 rounded border border-accent/30 bg-accent/10 px-3 py-2 text-sm text-accent">
              {error}
            </p>
          )}

          {registering && (
            <form className="mt-6 space-y-4" onSubmit={handleRegister}>
              <label className="block text-sm font-medium">
                Register as
                <select name="role" value={registerForm.role} onChange={updateRegisterField} className={fieldClass}>
                  <option value="student">Student</option>
                  <option value="faculty">Faculty</option>
                </select>
              </label>
              <label className="block text-sm font-medium">
                {registerForm.role === 'student' ? 'Roll number' : 'Employee ID'}
                <input name="loginId" value={registerForm.loginId} onChange={updateRegisterField} className={fieldClass} required />
              </label>
              <label className="block text-sm font-medium">
                Full name
                <input name="fullName" value={registerForm.fullName} onChange={updateRegisterField} className={fieldClass} required />
              </label>
              <label className="block text-sm font-medium">
                Date of birth (DD-MM-YYYY), optional
                <input name="dateOfBirth" value={registerForm.dateOfBirth} onChange={updateRegisterField} placeholder="12-08-2004" className={fieldClass} />
              </label>
              <label className="block text-sm font-medium">
                School
                <select name="schoolId" value={registerForm.schoolId} onChange={updateRegisterField} className={fieldClass} required>
                  <option value="">Select school</option>
                  {options.schools.map((school) => (
                    <option key={school.id} value={school.id}>{school.code} — {school.name}</option>
                  ))}
                </select>
              </label>
              <label className="block text-sm font-medium">
                Department
                <select name="departmentId" value={registerForm.departmentId} onChange={updateRegisterField} className={fieldClass} required>
                  <option value="">Select department</option>
                  {departments.map((department) => (
                    <option key={department.id} value={department.id}>{department.code} — {department.name}</option>
                  ))}
                </select>
              </label>
              {registerForm.role === 'student' && (
                <>
                  <label className="block text-sm font-medium">
                    Program
                    <select name="programId" value={registerForm.programId} onChange={updateRegisterField} className={fieldClass} required>
                      <option value="">Select program</option>
                      {programs.map((program) => (
                        <option key={program.id} value={program.id}>{program.code} — {program.name}</option>
                      ))}
                    </select>
                  </label>
                  <label className="block text-sm font-medium">
                    Semester
                    <select name="semesterId" value={registerForm.semesterId} onChange={updateRegisterField} className={fieldClass} required>
                      <option value="">Select semester</option>
                      {semesters.map((semester) => (
                        <option key={semester.id} value={semester.id}>Semester {semester.number}</option>
                      ))}
                    </select>
                  </label>
                </>
              )}
              <label className="block text-sm font-medium">
                Password
                <input type="password" name="password" value={registerForm.password} onChange={updateRegisterField} className={fieldClass} autoComplete="new-password" required />
              </label>
              <label className="block text-sm font-medium">
                Confirm password
                <input type="password" name="confirmPassword" value={registerForm.confirmPassword} onChange={updateRegisterField} className={fieldClass} autoComplete="new-password" required />
              </label>
              <p className="text-xs text-ink/60">Use at least 8 characters. Avoid common passwords.</p>
              <button
                type="submit"
                disabled={busy}
                className="w-full rounded bg-sea px-4 py-2.5 font-semibold text-card disabled:opacity-60"
              >
                Register
              </button>
              <button
                type="button"
                onClick={showSignIn}
                className="w-full text-sm text-sea underline"
              >
                Already registered? Sign in
              </button>
            </form>
          )}

          {!registering && step === 'id' && (
            <form className="mt-6 space-y-4" onSubmit={handleIdentify}>
              <label className="block text-sm font-medium">
                Roll number, employee ID, or admin ID
                <input
                  name="loginId"
                  value={form.loginId}
                  onChange={updateField}
                  className="mt-1 w-full rounded border border-rule bg-paper px-3 py-2 outline-none focus:border-sea"
                  autoComplete="username"
                  required
                />
              </label>
              <button
                type="submit"
                disabled={busy}
                className="w-full rounded bg-sea px-4 py-2.5 font-semibold text-card disabled:opacity-60"
              >
                Continue
              </button>
              <button
                type="button"
                onClick={showRegister}
                className="w-full text-sm text-sea underline"
              >
                New user? Register
              </button>
            </form>
          )}

          {step === 'dob' && (
            <form className="mt-6 space-y-4" onSubmit={handleDob}>
              <label className="block text-sm font-medium">
                Date of birth (DD-MM-YYYY)
                <input
                  name="dateOfBirth"
                  value={form.dateOfBirth}
                  onChange={updateField}
                  placeholder="12-08-2004"
                  className="mt-1 w-full rounded border border-rule bg-paper px-3 py-2 outline-none focus:border-sea"
                  required
                />
              </label>
              <button
                type="submit"
                disabled={busy}
                className="w-full rounded bg-sea px-4 py-2.5 font-semibold text-card disabled:opacity-60"
              >
                Verify and continue
              </button>
            </form>
          )}

          {step === 'password' && (
            <form className="mt-6 space-y-4" onSubmit={handleLogin}>
              <label className="block text-sm font-medium">
                Password
                <input
                  type="password"
                  name="password"
                  value={form.password}
                  onChange={updateField}
                  className="mt-1 w-full rounded border border-rule bg-paper px-3 py-2 outline-none focus:border-sea"
                  autoComplete="current-password"
                  required
                />
              </label>
              <button
                type="submit"
                disabled={busy}
                className="w-full rounded bg-sea px-4 py-2.5 font-semibold text-card disabled:opacity-60"
              >
                Sign in
              </button>
              <button
                type="button"
                onClick={startPasswordReset}
                className="w-full text-sm text-sea underline"
              >
                Forgot password? Reset with date of birth
              </button>
            </form>
          )}

          {step === 'set-password' && (
            <form className="mt-6 space-y-4" onSubmit={handleSetPassword}>
              <label className="block text-sm font-medium">
                New password
                <input
                  type="password"
                  name="password"
                  value={form.password}
                  onChange={updateField}
                  className="mt-1 w-full rounded border border-rule bg-paper px-3 py-2 outline-none focus:border-sea"
                  autoComplete="new-password"
                  required
                />
              </label>
              <label className="block text-sm font-medium">
                Confirm password
                <input
                  type="password"
                  name="confirmPassword"
                  value={form.confirmPassword}
                  onChange={updateField}
                  className="mt-1 w-full rounded border border-rule bg-paper px-3 py-2 outline-none focus:border-sea"
                  autoComplete="new-password"
                  required
                />
              </label>
              <p className="text-xs text-ink/60">Use at least 8 characters. Avoid common passwords.</p>
              <button
                type="submit"
                disabled={busy}
                className="w-full rounded bg-sea px-4 py-2.5 font-semibold text-card disabled:opacity-60"
              >
                Save password and enter
              </button>
            </form>
          )}

          {step !== 'id' && (
            <button
              type="button"
              onClick={goBack}
              className="mt-4 text-sm text-sea underline"
            >
              Back
            </button>
          )}
        </div>
      </section>
    </div>
  )
}
