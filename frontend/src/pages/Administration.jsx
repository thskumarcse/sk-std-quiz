import { useEffect, useMemo, useState } from 'react'
import { NavLink, Navigate, useParams } from 'react-router-dom'
import DashboardLayout from '../components/DashboardLayout'
import useAdminData, { semestersFor } from '../hooks/useAdminData'
import api, { downloadFile, ensureCsrf, getErrorMessage } from '../services/api'

const tabs = [
  { id: 'schools', label: 'Schools' },
  { id: 'departments', label: 'Departments' },
  { id: 'programs', label: 'Programs' },
  { id: 'semesters', label: 'Semesters' },
  { id: 'subjects', label: 'Subjects' },
  { id: 'students', label: 'Students' },
  { id: 'faculty', label: 'Faculty' },
  { id: 'users', label: 'Users' },
]

const emptySchool = { name: '', code: '' }
const emptyDepartment = { name: '', code: '', school_id: '' }
const emptyProgram = { name: '', code: '', department_id: '', duration_semesters: '8' }
const emptySemester = { program_id: '', number: '' }
const emptyStudent = {
  roll_no: '',
  full_name: '',
  school_id: '',
  department_id: '',
  program_id: '',
  semester_id: '',
}
const emptyStudentFilters = { school_id: '', department_id: '', program_id: '', semester_id: '' }
const emptyFaculty = { emp_id: '', full_name: '', school_id: '', department_id: '' }
const emptySubject = { name: '', code: '', program_id: '', semester_id: '', faculty_id: '' }

function Field({ children }) {
  return <div className="mt-4 grid gap-3">{children}</div>
}

function Input(props) {
  return <input className="rounded border border-rule bg-paper px-3 py-2" {...props} />
}

function Select(props) {
  return <select className="rounded border border-rule bg-paper px-3 py-2" {...props} />
}

function keepId(currentId, items) {
  if (items.some((item) => String(item.id) === String(currentId))) {
    return currentId
  }
  return items[0]?.id || ''
}

function toId(value) {
  const number = Number(value)
  return Number.isInteger(number) && number > 0 ? number : ''
}

function availableSemesterNumbers(program, currentNumber = '') {
  if (!program) return []
  const used = new Set(program.semesters.map((semester) => semester.number))
  const numbers = []
  for (let number = 1; number <= program.duration_semesters; number += 1) {
    if (!used.has(number) || String(number) === String(currentNumber)) {
      numbers.push(number)
    }
  }
  return numbers
}

function ActionButtons({ onEdit, onDelete }) {
  return (
    <div className="flex justify-end gap-3">
      {onEdit && (
        <button type="button" onClick={onEdit} className="text-sea underline">
          Edit
        </button>
      )}
      {onDelete && (
        <button type="button" onClick={onDelete} className="text-accent underline">
          Delete
        </button>
      )}
    </div>
  )
}

export default function Administration() {
  const { tab } = useParams()
  const data = useAdminData()
  const [editingId, setEditingId] = useState(null)
  const [schoolForm, setSchoolForm] = useState(emptySchool)
  const [departmentForm, setDepartmentForm] = useState(emptyDepartment)
  const [programForm, setProgramForm] = useState(emptyProgram)
  const [semesterForm, setSemesterForm] = useState(emptySemester)
  const [studentForm, setStudentForm] = useState(emptyStudent)
  const [studentFilters, setStudentFilters] = useState(emptyStudentFilters)
  const [studentFile, setStudentFile] = useState(null)
  const [studentUploadBusy, setStudentUploadBusy] = useState(false)
  const [facultyForm, setFacultyForm] = useState(emptyFaculty)
  const [subjectForm, setSubjectForm] = useState(emptySubject)

  useEffect(() => {
    setEditingId(null)
    setSchoolForm(emptySchool)
    setDepartmentForm(emptyDepartment)
    setProgramForm(emptyProgram)
    setSemesterForm(emptySemester)
    setStudentForm(emptyStudent)
    setStudentFilters(emptyStudentFilters)
    setStudentFile(null)
    setFacultyForm(emptyFaculty)
    setSubjectForm(emptySubject)
  }, [tab])

  useEffect(() => {
    setDepartmentForm((current) => ({
      ...current,
      school_id: keepId(current.school_id, data.schools),
    }))
    setProgramForm((current) => ({
      ...current,
      department_id: keepId(current.department_id, data.departments),
    }))
    setSemesterForm((current) => {
      const programId = keepId(current.program_id, data.programs)
      const program = data.programs.find((item) => String(item.id) === String(programId))
      const numbers = availableSemesterNumbers(program, current.number)
      return {
        ...current,
        program_id: programId,
        number: numbers.some((number) => String(number) === String(current.number))
          ? current.number
          : (numbers[0] || ''),
      }
    })
    setFacultyForm((current) => {
      const schoolId = keepId(current.school_id, data.schools)
      const departments = data.departments.filter((item) => String(item.school.id) === String(schoolId))
      return {
        ...current,
        school_id: schoolId,
        department_id: keepId(current.department_id, departments),
      }
    })
    setStudentForm((current) => {
      const schoolId = keepId(current.school_id, data.schools)
      const departments = data.departments.filter((item) => String(item.school.id) === String(schoolId))
      const departmentId = keepId(current.department_id, departments)
      const programs = data.programs.filter((item) => String(item.department.id) === String(departmentId))
      const programId = keepId(current.program_id, programs)
      const semesters = semestersFor(data.programs, programId)
      return {
        ...current,
        school_id: schoolId,
        department_id: departmentId,
        program_id: programId,
        semester_id: keepId(current.semester_id, semesters),
      }
    })
    setSubjectForm((current) => {
      const programId = keepId(current.program_id, data.programs)
      const semesters = semestersFor(data.programs, programId)
      return {
        ...current,
        program_id: programId,
        semester_id: keepId(current.semester_id, semesters),
        faculty_id: keepId(current.faculty_id, data.facultyMembers),
      }
    })
  }, [tab, data.schools, data.departments, data.programs, data.facultyMembers])

  const facultyFormDepartments = data.departments.filter(
    (department) => String(department.school.id) === String(facultyForm.school_id),
  )
  const studentFormDepartments = data.departments.filter(
    (department) => String(department.school.id) === String(studentForm.school_id),
  )
  const studentFormPrograms = data.programs.filter(
    (program) => String(program.department.id) === String(studentForm.department_id),
  )
  const filterDepartments = data.departments.filter(
    (department) => !studentFilters.school_id || String(department.school.id) === String(studentFilters.school_id),
  )
  const filterPrograms = data.programs.filter((program) => {
    if (studentFilters.department_id) {
      return String(program.department.id) === String(studentFilters.department_id)
    }
    if (studentFilters.school_id) {
      return String(program.department.school.id) === String(studentFilters.school_id)
    }
    return true
  })
  const filterSemesters = studentFilters.program_id
    ? semestersFor(data.programs, studentFilters.program_id)
    : data.semesters

  const selectedSemesterProgram = data.programs.find(
    (program) => String(program.id) === String(semesterForm.program_id),
  )
  const semesterNumberOptions = availableSemesterNumbers(
    selectedSemesterProgram,
    editingId ? semesterForm.number : '',
  )

  const studentSemesters = useMemo(
    () => semestersFor(data.programs, studentForm.program_id),
    [data.programs, studentForm.program_id],
  )
  const subjectSemesters = useMemo(
    () => semestersFor(data.programs, subjectForm.program_id),
    [data.programs, subjectForm.program_id],
  )

  if (!tabs.some((item) => item.id === tab)) {
    return <Navigate to="/admin/administration/schools" replace />
  }

  const students = data.users.filter((user) => {
    if (user.role !== 'student') return false
    const profile = user.profile
    if (studentFilters.school_id && String(profile?.school?.id) !== String(studentFilters.school_id)) return false
    if (studentFilters.department_id && String(profile?.department?.id) !== String(studentFilters.department_id)) return false
    if (studentFilters.program_id && String(profile?.program?.id) !== String(studentFilters.program_id)) return false
    if (studentFilters.semester_id && String(profile?.semester_id) !== String(studentFilters.semester_id)) return false
    return true
  })
  const facultyUsers = data.users.filter((user) => user.role === 'faculty')

  function cancelEdit(resetForm) {
    setEditingId(null)
    resetForm()
  }

  return (
    <DashboardLayout title="Administration">
      <section className="rounded-xl border border-rule bg-card p-6">
        <h1 className="font-serif text-3xl">Administration</h1>
        <p className="mt-2 text-ink/70">
          Add, edit, or delete academic records and user accounts one category at a time.
        </p>
        {data.message && <p className="mt-4 rounded bg-sea/10 px-3 py-2 text-sm text-sea">{data.message}</p>}
        {data.error && <p className="mt-4 rounded bg-accent/10 px-3 py-2 text-sm text-accent">{data.error}</p>}
      </section>

      <div className="mt-6 overflow-x-auto rounded-xl border border-rule bg-card p-2">
        <div className="flex min-w-max gap-1">
          {tabs.map((item) => (
            <NavLink
              key={item.id}
              to={`/admin/administration/${item.id}`}
              className={({ isActive }) => (
                `rounded-lg px-4 py-2 text-sm ${isActive ? 'bg-sea font-semibold text-card' : 'hover:bg-paper'}`
              )}
            >
              {item.label}
            </NavLink>
          ))}
        </div>
      </div>

      {data.loading ? (
        <p className="mt-6 text-sea">Loading administration data…</p>
      ) : (
        <div className="mt-6">
          {tab === 'schools' && (
            <TabPanel title="Schools" description="Add a school, then attach departments to it.">
              <form
                className="rounded-xl border border-rule bg-card p-5"
                onSubmit={async (event) => {
                  event.preventDefault()
                  const saved = editingId
                    ? await data.update(`/admin/schools/${editingId}/`, schoolForm, 'School updated.')
                    : await data.submit('/admin/schools/', schoolForm, 'School created.')
                  if (saved) {
                    setEditingId(null)
                    setSchoolForm(emptySchool)
                  }
                }}
              >
                <h2 className="font-semibold">{editingId ? 'Edit school' : 'Add school'}</h2>
                <Field>
                  <Input placeholder="School name" value={schoolForm.name} onChange={(e) => setSchoolForm({ ...schoolForm, name: e.target.value })} required />
                  <Input placeholder="School code" value={schoolForm.code} onChange={(e) => setSchoolForm({ ...schoolForm, code: e.target.value })} required />
                  <div className="flex gap-3">
                    <button type="submit" className="rounded bg-sea px-4 py-2 font-semibold text-card">
                      {editingId ? 'Save school' : 'Add school'}
                    </button>
                    {editingId && (
                      <button type="button" onClick={() => cancelEdit(() => setSchoolForm(emptySchool))} className="rounded border border-rule px-4 py-2">
                        Cancel
                      </button>
                    )}
                  </div>
                </Field>
              </form>
              <SimpleTable
                headers={['Code', 'Name', '']}
                rows={data.schools.map((school) => [
                  school.code,
                  school.name,
                  <ActionButtons
                    key={school.id}
                    onEdit={() => {
                      setEditingId(school.id)
                      setSchoolForm({ name: school.name, code: school.code })
                    }}
                    onDelete={() => data.remove(`/admin/schools/${school.id}/`, 'School deleted.', `Delete school ${school.code}?`)}
                  />,
                ])}
              />
            </TabPanel>
          )}

          {tab === 'departments' && (
            <TabPanel title="Departments" description="Each department belongs to one school.">
              <form
                className="rounded-xl border border-rule bg-card p-5"
                onSubmit={async (event) => {
                  event.preventDefault()
                  const payload = { ...departmentForm, school_id: toId(departmentForm.school_id) }
                  const saved = editingId
                    ? await data.update(`/admin/departments/${editingId}/`, payload, 'Department updated.')
                    : await data.submit('/admin/departments/', payload, 'Department created.')
                  if (saved) {
                    setEditingId(null)
                    setDepartmentForm({ ...emptyDepartment, school_id: departmentForm.school_id })
                  }
                }}
              >
                <h2 className="font-semibold">{editingId ? 'Edit department' : 'Add department'}</h2>
                <Field>
                  <Select value={departmentForm.school_id} onChange={(e) => setDepartmentForm({ ...departmentForm, school_id: e.target.value })} required>
                    <option value="">Select a school</option>
                    {data.schools.map((school) => (
                      <option key={school.id} value={school.id}>{school.name}</option>
                    ))}
                  </Select>
                  <Input placeholder="Department name" value={departmentForm.name} onChange={(e) => setDepartmentForm({ ...departmentForm, name: e.target.value })} required />
                  <Input placeholder="Department code" value={departmentForm.code} onChange={(e) => setDepartmentForm({ ...departmentForm, code: e.target.value })} required />
                  <div className="flex gap-3">
                    <button type="submit" className="rounded bg-sea px-4 py-2 font-semibold text-card">
                      {editingId ? 'Save department' : 'Add department'}
                    </button>
                    {editingId && (
                      <button
                        type="button"
                        onClick={() => cancelEdit(() => setDepartmentForm({ ...emptyDepartment, school_id: departmentForm.school_id }))}
                        className="rounded border border-rule px-4 py-2"
                      >
                        Cancel
                      </button>
                    )}
                  </div>
                </Field>
              </form>
              <SimpleTable
                headers={['Code', 'Name', 'School', '']}
                rows={data.departments.map((department) => [
                  department.code,
                  department.name,
                  department.school?.name,
                  <ActionButtons
                    key={department.id}
                    onEdit={() => {
                      setEditingId(department.id)
                      setDepartmentForm({
                        name: department.name,
                        code: department.code,
                        school_id: department.school?.id || '',
                      })
                    }}
                    onDelete={() => data.remove(`/admin/departments/${department.id}/`, 'Department deleted.', `Delete department ${department.code}?`)}
                  />,
                ])}
              />
            </TabPanel>
          )}

          {tab === 'programs' && (
            <TabPanel title="Programs" description="Add the program first. Semesters are entered separately on the Semesters tab. Most programs have 8 semesters. MTech, MSc, and MCA have 4.">
              <form
                className="rounded-xl border border-rule bg-card p-5"
                onSubmit={async (event) => {
                  event.preventDefault()
                  const payload = {
                    ...programForm,
                    department_id: toId(programForm.department_id),
                    duration_semesters: Number(programForm.duration_semesters),
                  }
                  const saved = editingId
                    ? await data.update(`/admin/programs/${editingId}/`, payload, 'Program updated.')
                    : await data.submit('/admin/programs/', payload, 'Program created. Add its semesters on the Semesters tab.')
                  if (saved) {
                    setEditingId(null)
                    setProgramForm({ ...emptyProgram, department_id: programForm.department_id })
                  }
                }}
              >
                <h2 className="font-semibold">{editingId ? 'Edit program' : 'Add program'}</h2>
                <Field>
                  <Select value={programForm.department_id} onChange={(e) => setProgramForm({ ...programForm, department_id: e.target.value })} required>
                    <option value="">Select a department</option>
                    {data.departments.map((department) => (
                      <option key={department.id} value={department.id}>{department.name}</option>
                    ))}
                  </Select>
                  <Input placeholder="Program name" value={programForm.name} onChange={(e) => setProgramForm({ ...programForm, name: e.target.value })} required />
                  <Input placeholder="Program code" value={programForm.code} onChange={(e) => setProgramForm({ ...programForm, code: e.target.value })} required />
                  <Select value={programForm.duration_semesters} onChange={(e) => setProgramForm({ ...programForm, duration_semesters: e.target.value })} required>
                    <option value="8">8 semesters</option>
                    <option value="4">4 semesters (MTech, MSc, MCA)</option>
                  </Select>
                  <div className="flex gap-3">
                    <button type="submit" className="rounded bg-sea px-4 py-2 font-semibold text-card">
                      {editingId ? 'Save program' : 'Add program'}
                    </button>
                    {editingId && (
                      <button
                        type="button"
                        onClick={() => cancelEdit(() => setProgramForm({ ...emptyProgram, department_id: programForm.department_id }))}
                        className="rounded border border-rule px-4 py-2"
                      >
                        Cancel
                      </button>
                    )}
                  </div>
                </Field>
              </form>
              <SimpleTable
                headers={['Code', 'Name', 'Department', 'Semesters', '']}
                rows={data.programs.map((program) => [
                  program.code,
                  program.name,
                  program.department?.name,
                  program.semesters.length,
                  <ActionButtons
                    key={program.id}
                    onEdit={() => {
                      setEditingId(program.id)
                      setProgramForm({
                        name: program.name,
                        code: program.code,
                        department_id: program.department?.id || '',
                        duration_semesters: program.duration_semesters === 4 ? '4' : '8',
                      })
                    }}
                    onDelete={() => data.remove(`/admin/programs/${program.id}/`, 'Program deleted.', `Delete program ${program.code}?`)}
                  />,
                ])}
              />
            </TabPanel>
          )}

          {tab === 'semesters' && (
            <TabPanel title="Semesters" description="Add each semester to a program. A program with 8 semesters can have Semester 1 to 8. MTech, MSc, and MCA can have Semester 1 to 4.">
              <form
                className="rounded-xl border border-rule bg-card p-5"
                onSubmit={async (event) => {
                  event.preventDefault()
                  const payload = {
                    program_id: toId(semesterForm.program_id),
                    number: Number(semesterForm.number),
                  }
                  const saved = editingId
                    ? await data.update(`/admin/semesters/${editingId}/`, payload, 'Semester updated.')
                    : await data.submit('/admin/semesters/', payload, 'Semester added.')
                  if (saved) {
                    setEditingId(null)
                    setSemesterForm({ ...emptySemester, program_id: semesterForm.program_id })
                  }
                }}
              >
                <h2 className="font-semibold">{editingId ? 'Edit semester' : 'Add semester'}</h2>
                <Field>
                  <Select
                    value={semesterForm.program_id}
                    onChange={(e) => {
                      const programId = e.target.value
                      const program = data.programs.find((item) => String(item.id) === String(programId))
                      const numbers = availableSemesterNumbers(program)
                      setSemesterForm({ program_id: programId, number: numbers[0] || '' })
                    }}
                    required
                  >
                    <option value="">Select a program</option>
                    {data.programs.map((program) => (
                      <option key={program.id} value={program.id}>
                        {program.code} · {program.name} ({program.duration_semesters} semesters)
                      </option>
                    ))}
                  </Select>
                  <Select
                    value={semesterForm.number}
                    onChange={(e) => setSemesterForm({ ...semesterForm, number: e.target.value })}
                    required
                  >
                    <option value="">Select a semester</option>
                    {semesterNumberOptions.map((number) => (
                      <option key={number} value={number}>Semester {number}</option>
                    ))}
                  </Select>
                  <div className="flex gap-3">
                    <button type="submit" className="rounded bg-sea px-4 py-2 font-semibold text-card">
                      {editingId ? 'Save semester' : 'Add semester'}
                    </button>
                    {editingId && (
                      <button
                        type="button"
                        onClick={() => cancelEdit(() => setSemesterForm({ ...emptySemester, program_id: semesterForm.program_id }))}
                        className="rounded border border-rule px-4 py-2"
                      >
                        Cancel
                      </button>
                    )}
                  </div>
                </Field>
              </form>
              <SimpleTable
                headers={['Program', 'Semester', '']}
                rows={data.semesters.map((semester) => [
                  `${semester.program_code} · ${semester.program_name}`,
                  `Semester ${semester.number}`,
                  <ActionButtons
                    key={semester.id}
                    onEdit={() => {
                      setEditingId(semester.id)
                      setSemesterForm({
                        program_id: semester.program,
                        number: semester.number,
                      })
                    }}
                    onDelete={() => data.remove(
                      `/admin/semesters/${semester.id}/`,
                      'Semester deleted.',
                      `Delete Semester ${semester.number} of ${semester.program_code}?`,
                    )}
                  />,
                ])}
              />
            </TabPanel>
          )}

          {tab === 'subjects' && (
            <TabPanel title="Subjects" description="Assign each subject to a program, semester, and faculty member. CSE and IT faculty can teach both CSE and IT programs.">
              <form
                className="rounded-xl border border-rule bg-card p-5"
                onSubmit={async (event) => {
                  event.preventDefault()
                  const payload = {
                    ...subjectForm,
                    program_id: toId(subjectForm.program_id),
                    semester_id: toId(subjectForm.semester_id),
                    faculty_id: toId(subjectForm.faculty_id),
                  }
                  const saved = editingId
                    ? await data.update(`/subjects/admin/${editingId}/`, payload, 'Subject updated.')
                    : await data.submit('/subjects/', payload, 'Subject created and assigned to the selected faculty member.')
                  if (saved) {
                    setEditingId(null)
                    setSubjectForm({
                      ...emptySubject,
                      program_id: subjectForm.program_id,
                      semester_id: subjectForm.semester_id,
                      faculty_id: subjectForm.faculty_id,
                    })
                  }
                }}
              >
                <h2 className="font-semibold">{editingId ? 'Edit subject' : 'Add subject'}</h2>
                <div className="mt-4 grid gap-3 md:grid-cols-2">
                  <Input placeholder="Subject name" value={subjectForm.name} onChange={(e) => setSubjectForm({ ...subjectForm, name: e.target.value })} required />
                  <Input placeholder="Subject code" value={subjectForm.code} onChange={(e) => setSubjectForm({ ...subjectForm, code: e.target.value })} required />
                  <Select
                    value={subjectForm.program_id}
                    onChange={(e) => {
                      const programId = e.target.value
                      const semesters = semestersFor(data.programs, programId)
                      setSubjectForm({ ...subjectForm, program_id: programId, semester_id: semesters[0]?.id || '' })
                    }}
                    required
                  >
                    <option value="">Select a program</option>
                    {data.programs.map((program) => (
                      <option key={program.id} value={program.id}>{program.name}</option>
                    ))}
                  </Select>
                  <Select value={subjectForm.semester_id} onChange={(e) => setSubjectForm({ ...subjectForm, semester_id: e.target.value })} required>
                    <option value="">Select a semester</option>
                    {subjectSemesters.map((semester) => (
                      <option key={semester.id} value={semester.id}>Semester {semester.number}</option>
                    ))}
                  </Select>
                  <Select value={subjectForm.faculty_id} onChange={(e) => setSubjectForm({ ...subjectForm, faculty_id: e.target.value })} required>
                    <option value="">Select a faculty member</option>
                    {data.facultyMembers.filter((member) => {
                      const program = data.programs.find((item) => String(item.id) === String(subjectForm.program_id))
                      if (!program || member.role === 'admin') return true
                      const programCode = program.department.code
                      if (programCode === 'CSE' || programCode === 'IT') {
                        return member.department_code === 'CSE' || member.department_code === 'IT'
                      }
                      return member.department_code === programCode
                    }).map((member) => (
                      <option key={member.id} value={member.id}>{member.full_name} ({member.username})</option>
                    ))}
                  </Select>
                  <div className="flex gap-3">
                    <button type="submit" className="rounded bg-sea px-4 py-2 font-semibold text-card">
                      {editingId ? 'Save subject' : 'Add subject'}
                    </button>
                    {editingId && (
                      <button
                        type="button"
                        onClick={() => cancelEdit(() => setSubjectForm({
                          ...emptySubject,
                          program_id: subjectForm.program_id,
                          semester_id: subjectForm.semester_id,
                          faculty_id: subjectForm.faculty_id,
                        }))}
                        className="rounded border border-rule px-4 py-2"
                      >
                        Cancel
                      </button>
                    )}
                  </div>
                </div>
              </form>
              <SimpleTable
                headers={['Code', 'Name', 'Program', 'Semester', 'Faculty', 'Questions', '']}
                rows={data.subjects.map((subject) => [
                  subject.code,
                  subject.name,
                  subject.program_name,
                  subject.semester_number,
                  subject.faculty_name || 'Unassigned',
                  <NavLink
                    to={`/admin/questions?subject=${subject.id}`}
                    className="text-sea underline"
                  >
                    {subject.question_count} question{subject.question_count === 1 ? '' : 's'}
                  </NavLink>,
                  <ActionButtons
                    key={subject.id}
                    onEdit={() => {
                      setEditingId(subject.id)
                      setSubjectForm({
                        name: subject.name,
                        code: subject.code,
                        program_id: subject.program,
                        semester_id: subject.semester,
                        faculty_id: subject.faculty || '',
                      })
                    }}
                    onDelete={() => data.remove(`/subjects/admin/${subject.id}/`, 'Subject deleted.', `Delete subject ${subject.code}?`)}
                  />,
                ])}
              />
            </TabPanel>
          )}

          {tab === 'students' && (
            <TabPanel title="Students" description="Register each student in a batch, such as BCA Semester 2. The batch is the school, department, program, and semester.">
              <form
                className="rounded-xl border border-rule bg-card p-5"
                onSubmit={async (event) => {
                  event.preventDefault()
                  const payload = {
                    roll_no: studentForm.roll_no,
                    full_name: studentForm.full_name,
                    program_id: toId(studentForm.program_id),
                    semester_id: toId(studentForm.semester_id),
                  }
                  const saved = editingId
                    ? await data.update(`/admin/students/${editingId}/`, payload, 'Student updated.')
                    : await data.submit('/admin/students/', payload, 'Student registered. They can activate the account with the roll number.')
                  if (saved) {
                    setEditingId(null)
                    setStudentForm({
                      ...emptyStudent,
                      school_id: studentForm.school_id,
                      department_id: studentForm.department_id,
                      program_id: studentForm.program_id,
                      semester_id: studentForm.semester_id,
                    })
                  }
                }}
              >
                <h2 className="font-semibold">{editingId ? 'Edit student' : 'Register student'}</h2>
                <Field>
                  <Input placeholder="Roll number" value={studentForm.roll_no} onChange={(e) => setStudentForm({ ...studentForm, roll_no: e.target.value })} required />
                  <Input placeholder="Full name" value={studentForm.full_name} onChange={(e) => setStudentForm({ ...studentForm, full_name: e.target.value })} required />
                  <Select
                    value={studentForm.school_id}
                    onChange={(e) => {
                      const schoolId = e.target.value
                      const departments = data.departments.filter((item) => String(item.school.id) === String(schoolId))
                      const departmentId = departments[0]?.id || ''
                      const programs = data.programs.filter((item) => String(item.department.id) === String(departmentId))
                      const programId = programs[0]?.id || ''
                      const semesters = semestersFor(data.programs, programId)
                      setStudentForm({
                        ...studentForm,
                        school_id: schoolId,
                        department_id: departmentId,
                        program_id: programId,
                        semester_id: semesters[0]?.id || '',
                      })
                    }}
                    required
                  >
                    <option value="">Select a school</option>
                    {data.schools.map((school) => (
                      <option key={school.id} value={school.id}>{school.name}</option>
                    ))}
                  </Select>
                  <Select
                    value={studentForm.department_id}
                    onChange={(e) => {
                      const departmentId = e.target.value
                      const programs = data.programs.filter((item) => String(item.department.id) === String(departmentId))
                      const programId = programs[0]?.id || ''
                      const semesters = semestersFor(data.programs, programId)
                      setStudentForm({
                        ...studentForm,
                        department_id: departmentId,
                        program_id: programId,
                        semester_id: semesters[0]?.id || '',
                      })
                    }}
                    required
                  >
                    <option value="">Select a department</option>
                    {studentFormDepartments.map((department) => (
                      <option key={department.id} value={department.id}>{department.name}</option>
                    ))}
                  </Select>
                  <Select
                    value={studentForm.program_id}
                    onChange={(e) => {
                      const programId = e.target.value
                      const semesters = semestersFor(data.programs, programId)
                      setStudentForm({ ...studentForm, program_id: programId, semester_id: semesters[0]?.id || '' })
                    }}
                    required
                  >
                    <option value="">Select a program</option>
                    {studentFormPrograms.map((program) => (
                      <option key={program.id} value={program.id}>{program.code} — {program.name}</option>
                    ))}
                  </Select>
                  <Select value={studentForm.semester_id} onChange={(e) => setStudentForm({ ...studentForm, semester_id: e.target.value })} required>
                    <option value="">Select a semester</option>
                    {studentSemesters.map((semester) => (
                      <option key={semester.id} value={semester.id}>Semester {semester.number}</option>
                    ))}
                  </Select>
                  {studentForm.program_id && studentSemesters.length === 0 && (
                    <p className="text-sm text-accent">
                      Add the semester for this program first, for example BCA Semester 2.
                    </p>
                  )}
                  <div className="flex gap-3">
                    <button type="submit" className="rounded bg-sea px-4 py-2 font-semibold text-card">
                      {editingId ? 'Save student' : 'Add student'}
                    </button>
                    {editingId && (
                      <button
                        type="button"
                        onClick={() => cancelEdit(() => setStudentForm({
                          ...emptyStudent,
                          school_id: studentForm.school_id,
                          department_id: studentForm.department_id,
                          program_id: studentForm.program_id,
                          semester_id: studentForm.semester_id,
                        }))}
                        className="rounded border border-rule px-4 py-2"
                      >
                        Cancel
                      </button>
                    )}
                  </div>
                </Field>
              </form>

              <section className="rounded-xl border border-rule bg-card p-5">
                <h2 className="font-semibold">Bulk upload</h2>
                <p className="mt-1 text-sm text-ink/70">
                  Download the template, fill one student per row, then upload the CSV file. Each row must include the program code and semester, such as BCA and 2.
                </p>
                <div className="mt-4 flex flex-wrap items-end gap-3">
                  <button
                    type="button"
                    onClick={() => downloadFile('/admin/students/template/', 'student_upload_template.csv').catch((err) => {
                      data.setError(getErrorMessage(err, 'Could not download the template.'))
                    })}
                    className="rounded border border-sea px-4 py-2 font-semibold text-sea"
                  >
                    Download template
                  </button>
                  <form
                    className="flex flex-wrap items-end gap-3"
                    onSubmit={async (event) => {
                      event.preventDefault()
                      if (!studentFile) {
                        return
                      }
                      setStudentUploadBusy(true)
                      try {
                        await ensureCsrf()
                        const body = new FormData()
                        body.append('file', studentFile)
                        const response = await api.post('/admin/students/bulk/', body, {
                          headers: { 'Content-Type': undefined },
                        })
                        setStudentFile(null)
                        event.target.reset()
                        await data.reload()
                        data.setMessage(response.data.detail)
                      } catch (err) {
                        data.setError(getErrorMessage(err, 'Could not upload the students.'))
                      } finally {
                        setStudentUploadBusy(false)
                      }
                    }}
                  >
                    <input
                      type="file"
                      accept=".csv,text/csv"
                      onChange={(event) => setStudentFile(event.target.files?.[0] || null)}
                      className="text-sm"
                    />
                    <button
                      type="submit"
                      disabled={studentUploadBusy}
                      className="rounded bg-sea px-4 py-2 font-semibold text-card disabled:opacity-60"
                    >
                      Upload students
                    </button>
                  </form>
                </div>
              </section>

              <section className="rounded-xl border border-rule bg-card p-5">
                <h2 className="font-semibold">Filter students</h2>
                <div className="mt-4 grid gap-3 md:grid-cols-4">
                  <Select
                    value={studentFilters.school_id}
                    onChange={(e) => setStudentFilters({
                      school_id: e.target.value,
                      department_id: '',
                      program_id: '',
                      semester_id: '',
                    })}
                  >
                    <option value="">All schools</option>
                    {data.schools.map((school) => (
                      <option key={school.id} value={school.id}>{school.name}</option>
                    ))}
                  </Select>
                  <Select
                    value={studentFilters.department_id}
                    onChange={(e) => setStudentFilters({
                      ...studentFilters,
                      department_id: e.target.value,
                      program_id: '',
                      semester_id: '',
                    })}
                  >
                    <option value="">All departments</option>
                    {filterDepartments.map((department) => (
                      <option key={department.id} value={department.id}>{department.name}</option>
                    ))}
                  </Select>
                  <Select
                    value={studentFilters.program_id}
                    onChange={(e) => setStudentFilters({
                      ...studentFilters,
                      program_id: e.target.value,
                      semester_id: '',
                    })}
                  >
                    <option value="">All programs</option>
                    {filterPrograms.map((program) => (
                      <option key={program.id} value={program.id}>{program.code} — {program.name}</option>
                    ))}
                  </Select>
                  <Select
                    value={studentFilters.semester_id}
                    onChange={(e) => setStudentFilters({ ...studentFilters, semester_id: e.target.value })}
                  >
                    <option value="">All semesters</option>
                    {filterSemesters.map((semester) => (
                      <option key={semester.id} value={semester.id}>
                        {semester.program_code ? `${semester.program_code} · ` : ''}Semester {semester.number}
                      </option>
                    ))}
                  </Select>
                </div>
              </section>

              <SimpleTable
                headers={['Roll number', 'Name', 'School', 'Department', 'Batch', 'Status', '']}
                rows={students.map((user) => [
                  user.username,
                  user.full_name,
                  user.profile?.school?.name,
                  user.profile?.department?.name,
                  `${user.profile?.program?.code || ''} Semester ${user.profile?.semester || ''}`,
                  user.is_activated ? 'Activated' : 'Pending first login',
                  <ActionButtons
                    key={user.id}
                    onEdit={() => {
                      setEditingId(user.id)
                      setStudentForm({
                        roll_no: user.username,
                        full_name: user.full_name,
                        school_id: user.profile?.school?.id || '',
                        department_id: user.profile?.department?.id || '',
                        program_id: user.profile?.program?.id || '',
                        semester_id: user.profile?.semester_id || '',
                      })
                    }}
                    onDelete={() => data.remove(`/admin/students/${user.id}/`, 'Student deleted.', `Delete student ${user.username}?`)}
                  />,
                ])}
              />
            </TabPanel>
          )}

          {tab === 'faculty' && (
            <TabPanel title="Faculty" description="Register faculty with employee ID, name, school, and department. CSE and IT faculty can teach each other's programs.">
              <form
                className="rounded-xl border border-rule bg-card p-5"
                onSubmit={async (event) => {
                  event.preventDefault()
                  const payload = {
                    emp_id: facultyForm.emp_id,
                    full_name: facultyForm.full_name,
                    department_id: toId(facultyForm.department_id),
                  }
                  const saved = editingId
                    ? await data.update(`/admin/faculty/${editingId}/`, payload, 'Faculty updated.')
                    : await data.submit('/admin/faculty/', payload, 'Faculty registered. They can activate the account with the employee ID.')
                  if (saved) {
                    setEditingId(null)
                    setFacultyForm({
                      ...emptyFaculty,
                      school_id: facultyForm.school_id,
                      department_id: facultyForm.department_id,
                    })
                  }
                }}
              >
                <h2 className="font-semibold">{editingId ? 'Edit faculty' : 'Register faculty'}</h2>
                <Field>
                  <Input placeholder="Employee ID" value={facultyForm.emp_id} onChange={(e) => setFacultyForm({ ...facultyForm, emp_id: e.target.value })} required />
                  <Input placeholder="Full name" value={facultyForm.full_name} onChange={(e) => setFacultyForm({ ...facultyForm, full_name: e.target.value })} required />
                  <Select
                    value={facultyForm.school_id}
                    onChange={(e) => {
                      const schoolId = e.target.value
                      const departments = data.departments.filter((item) => String(item.school.id) === String(schoolId))
                      setFacultyForm({
                        ...facultyForm,
                        school_id: schoolId,
                        department_id: departments[0]?.id || '',
                      })
                    }}
                    required
                  >
                    <option value="">Select a school</option>
                    {data.schools.map((school) => (
                      <option key={school.id} value={school.id}>{school.name}</option>
                    ))}
                  </Select>
                  <Select value={facultyForm.department_id} onChange={(e) => setFacultyForm({ ...facultyForm, department_id: e.target.value })} required>
                    <option value="">Select a department</option>
                    {facultyFormDepartments.map((department) => (
                      <option key={department.id} value={department.id}>{department.name}</option>
                    ))}
                  </Select>
                  <div className="flex gap-3">
                    <button type="submit" className="rounded bg-sea px-4 py-2 font-semibold text-card">
                      {editingId ? 'Save faculty' : 'Add faculty'}
                    </button>
                    {editingId && (
                      <button
                        type="button"
                        onClick={() => cancelEdit(() => setFacultyForm({
                          ...emptyFaculty,
                          school_id: facultyForm.school_id,
                          department_id: facultyForm.department_id,
                        }))}
                        className="rounded border border-rule px-4 py-2"
                      >
                        Cancel
                      </button>
                    )}
                  </div>
                </Field>
              </form>
              <SimpleTable
                headers={['Employee ID', 'Name', 'School', 'Department', 'Status', '']}
                rows={facultyUsers.map((user) => [
                  user.username,
                  user.full_name,
                  user.profile?.school?.name,
                  user.profile?.department?.name,
                  user.is_activated ? 'Activated' : 'Pending first login',
                  <ActionButtons
                    key={user.id}
                    onEdit={() => {
                      setEditingId(user.id)
                      setFacultyForm({
                        emp_id: user.username,
                        full_name: user.full_name,
                        school_id: user.profile?.school?.id || '',
                        department_id: user.profile?.department?.id || '',
                      })
                    }}
                    onDelete={() => data.remove(`/admin/faculty/${user.id}/`, 'Faculty deleted.', `Delete faculty ${user.username}?`)}
                  />,
                ])}
              />
            </TabPanel>
          )}

          {tab === 'users' && (
            <TabPanel title="Users" description="Review account status, reset first-login activation, or delete an account.">
              <div className="overflow-x-auto rounded-xl border border-rule bg-card p-5">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-rule text-ink/60">
                      <th className="py-2">ID</th>
                      <th>Name</th>
                      <th>Role</th>
                      <th>Status</th>
                      <th></th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.users.map((user) => (
                      <tr key={user.id} className="border-b border-rule/70">
                        <td className="py-2">{user.username}</td>
                        <td>{user.full_name}</td>
                        <td className="capitalize">{user.role}</td>
                        <td>{user.is_activated ? 'Activated' : 'Pending first login'}</td>
                        <td className="text-right">
                          <div className="flex justify-end gap-3">
                            {user.role !== 'admin' && (
                              <button type="button" onClick={() => data.resetActivation(user.id)} className="text-sea underline">
                                Reset activation
                              </button>
                            )}
                            {user.role !== 'admin' && (
                              <button
                                type="button"
                                onClick={() => data.remove(`/admin/users/${user.id}/`, 'User deleted.', `Delete user ${user.username}?`)}
                                className="text-accent underline"
                              >
                                Delete
                              </button>
                            )}
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </TabPanel>
          )}
        </div>
      )}
    </DashboardLayout>
  )
}

function TabPanel({ title, description, children }) {
  return (
    <div className="space-y-6">
      <div>
        <h2 className="font-serif text-2xl">{title}</h2>
        <p className="mt-1 text-sm text-ink/70">{description}</p>
      </div>
      {children}
    </div>
  )
}

function SimpleTable({ headers, rows }) {
  return (
    <div className="overflow-x-auto rounded-xl border border-rule bg-card p-5">
      <table className="w-full text-left text-sm">
        <thead>
          <tr className="border-b border-rule text-ink/60">
            {headers.map((header, index) => (
              <th key={`${header}-${index}`} className="py-2 pr-4">{header}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) => (
            <tr key={index} className="border-b border-rule/70">
              {row.map((cell, cellIndex) => (
                <td key={cellIndex} className="py-2 pr-4">{cell}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
