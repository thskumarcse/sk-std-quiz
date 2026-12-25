import { useEffect, useState } from 'react'
import DashboardLayout from '../components/DashboardLayout'
import api, { downloadFile, getErrorMessage } from '../services/api'

function currentPeriod() {
  const now = new Date()
  return {
    year: now.getFullYear(),
    period: now.getMonth() < 6 ? 'jan-jun' : 'jul-dec',
  }
}

export default function SemesterReports() {
  const defaults = currentPeriod()
  const [year, setYear] = useState(defaults.year)
  const [period, setPeriod] = useState(defaults.period)
  const [departments, setDepartments] = useState([])
  const [departmentId, setDepartmentId] = useState('')
  const [rows, setRows] = useState([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function loadReport(nextYear = year, nextPeriod = period, nextDepartmentId = departmentId) {
    if (!nextDepartmentId) {
      setRows([])
      return
    }
    setLoading(true)
    setError('')
    try {
      const response = await api.get('/quizzes/reports/semester/', {
        params: { year: nextYear, period: nextPeriod, department_id: nextDepartmentId },
      })
      setRows(response.data.rows)
    } catch (err) {
      setError(getErrorMessage(err, 'Could not load the semester report.'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    async function load() {
      const response = await api.get('/quizzes/options/')
      const nextDepartments = response.data.departments || []
      setDepartments(nextDepartments)
      const firstSubject = (response.data.subjects || [])[0]
      const subjectProgram = (response.data.programs || []).find(
        (program) => program.id === firstSubject?.program_id,
      )
      const firstId = subjectProgram
        ? String(subjectProgram.department_id)
        : (nextDepartments[0] ? String(nextDepartments[0].id) : '')
      setDepartmentId(firstId)
      await loadReport(defaults.year, defaults.period, firstId)
    }
    load().catch((err) => {
      setError(getErrorMessage(err, 'Could not load departments.'))
    })
  }, [])

  const periodLabel = period === 'jan-jun' ? 'January–June' : 'July–December'

  return (
    <DashboardLayout title="Reports">
      <section className="rounded-xl border border-rule bg-card p-6">
        <h1 className="font-serif text-3xl">Consolidated semester report</h1>
        <p className="mt-2 text-ink/70">
          One semester runs from January to June, and the next from July to December.
          The report lists each quiz, the batch, and the date it was conducted.
        </p>
        <div className="mt-4 flex flex-wrap items-end gap-3">
          <label className="grid gap-1 text-sm">
            Year
            <input
              type="number"
              min="2000"
              max="2100"
              value={year}
              onChange={(event) => setYear(Number(event.target.value))}
              className="rounded border border-rule bg-paper px-3 py-2"
            />
          </label>
          <label className="grid gap-1 text-sm">
            Department
            <select
              value={departmentId}
              onChange={(event) => setDepartmentId(event.target.value)}
              className="rounded border border-rule bg-paper px-3 py-2"
            >
              <option value="">Select department</option>
              {departments.map((department) => (
                <option key={department.id} value={department.id}>
                  {department.code} — {department.name}
                </option>
              ))}
            </select>
          </label>
          <label className="grid gap-1 text-sm">
            Semester
            <select
              value={period}
              onChange={(event) => setPeriod(event.target.value)}
              className="rounded border border-rule bg-paper px-3 py-2"
            >
              <option value="jan-jun">January–June</option>
              <option value="jul-dec">July–December</option>
            </select>
          </label>
          <button
            type="button"
            onClick={() => loadReport()}
            className="rounded bg-sea px-4 py-2 text-sm font-semibold text-card"
          >
            Show report
          </button>
          <button
            type="button"
            onClick={() => downloadFile(
              `/quizzes/reports/semester/excel/?year=${year}&period=${period}&department_id=${departmentId}`,
              `semester_report_${year}_${period}.xlsx`,
            ).catch((err) => setError(getErrorMessage(err, 'Could not download the Excel file.')))}
            className="rounded border border-sea px-4 py-2 text-sm font-semibold text-sea"
          >
            Excel
          </button>
          <button
            type="button"
            onClick={() => downloadFile(
              `/quizzes/reports/semester/pdf/?year=${year}&period=${period}&department_id=${departmentId}`,
              `semester_report_${year}_${period}.pdf`,
            ).catch((err) => setError(getErrorMessage(err, 'Could not download the PDF.')))}
            className="rounded border border-sea px-4 py-2 text-sm font-semibold text-sea"
          >
            PDF
          </button>
        </div>
        {error && <p className="mt-4 rounded bg-accent/10 px-3 py-2 text-sm text-accent">{error}</p>}
      </section>

      <section className="mt-6 overflow-hidden rounded-xl border border-rule bg-card">
        <div className="border-b border-rule px-4 py-3 text-sm text-ink/70">
          {periodLabel} {year}
        </div>
        {loading ? (
          <p className="p-6 text-sm text-ink/70">Loading report…</p>
        ) : rows.length === 0 ? (
          <p className="p-6 text-sm text-ink/70">No quiz was conducted in this semester.</p>
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="bg-paper text-ink/70">
              <tr>
                <th className="px-4 py-3 font-semibold">Quiz name</th>
                <th className="px-4 py-3 font-semibold">Batch</th>
                <th className="px-4 py-3 font-semibold">Date</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={`${row.quiz_name}-${row.batch}-${row.date}`} className="border-t border-rule">
                  <td className="px-4 py-3">{row.quiz_name}</td>
                  <td className="px-4 py-3">{row.batch}</td>
                  <td className="px-4 py-3">{row.date}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </DashboardLayout>
  )
}
