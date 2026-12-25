import { Link } from 'react-router-dom'
import DashboardLayout from '../components/DashboardLayout'
import useAdminData from '../hooks/useAdminData'

export default function AdminDashboard() {
  const data = useAdminData()
  const studentCount = data.users.filter((user) => user.role === 'student').length
  const facultyCount = data.users.filter((user) => user.role === 'faculty').length

  const cards = [
    ['Schools', data.schools.length, '/admin/administration/schools'],
    ['Departments', data.departments.length, '/admin/administration/departments'],
    ['Programs', data.programs.length, '/admin/administration/programs'],
    ['Semesters', data.semesters.length, '/admin/administration/semesters'],
    ['Subjects', data.subjects.length, '/admin/administration/subjects'],
    ['Questions', data.questions.length, '/admin/questions'],
    ['Quizzes', data.quizzes.length, '/admin/quizzes'],
    ['Students', studentCount, '/admin/administration/students'],
    ['Faculty', facultyCount, '/admin/administration/faculty'],
    ['Users', data.users.length, '/admin/administration/users'],
  ]

  return (
    <DashboardLayout title="Administrator dashboard">
      <section className="rounded-xl border border-rule bg-card p-6">
        <h1 className="font-serif text-3xl">Administrator overview</h1>
        <p className="mt-2 text-ink/70">
          Academic records and user accounts are maintained in Administration.
        </p>
        {data.error && <p className="mt-4 rounded bg-accent/10 px-3 py-2 text-sm text-accent">{data.error}</p>}
        <div className="mt-4 flex flex-wrap gap-3">
          <Link
            to="/admin/administration/schools"
            className="inline-block rounded bg-sea px-4 py-2 font-semibold text-card"
          >
            Open Administration
          </Link>
          <Link
            to="/admin/quizzes/new"
            className="inline-block rounded border border-sea px-4 py-2 font-semibold text-sea"
          >
            Create quiz
          </Link>
          <Link
            to="/admin/quizzes"
            className="inline-block rounded border border-sea px-4 py-2 font-semibold text-sea"
          >
            View results
          </Link>
        </div>
      </section>

      <div className="mt-6 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {cards.map(([label, count, to]) => (
          <Link key={label} to={to} className="rounded-xl border border-rule bg-card p-5 hover:border-sea">
            <p className="text-sm text-ink/60">{label}</p>
            <p className="mt-2 font-serif text-3xl">{data.loading ? '—' : count}</p>
          </Link>
        ))}
      </div>
    </DashboardLayout>
  )
}
