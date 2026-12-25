import { NavLink, useLocation } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

const linksByRole = {
  admin: [
    { to: '/admin', label: 'Overview', end: true },
    { to: '/admin/administration/schools', label: 'Administration', matchPrefix: '/admin/administration' },
    { to: '/admin/questions', label: 'Questions', matchPrefix: '/admin/questions' },
    { to: '/admin/quizzes', label: 'Quizzes', matchPrefix: '/admin/quizzes' },
    { to: '/admin/interactive', label: 'Interactive Quiz', matchPrefix: '/admin/interactive' },
    { to: '/admin/quizzes', label: 'Results', matchPrefix: '/admin/quizzes/' },
    { to: '/admin/reports', label: 'Reports', matchPrefix: '/admin/reports' },
  ],
  faculty: [
    { to: '/faculty', label: 'Overview', end: true },
    { to: '/faculty/questions', label: 'Questions', matchPrefix: '/faculty/questions' },
    { to: '/faculty/quizzes', label: 'Quizzes', matchPrefix: '/faculty/quizzes' },
    { to: '/faculty/interactive', label: 'Interactive Quiz', matchPrefix: '/faculty/interactive' },
    { to: '/faculty/quizzes', label: 'Results', matchPrefix: '/faculty/quizzes' },
    { to: '/faculty/reports', label: 'Reports', matchPrefix: '/faculty/reports' },
  ],
  student: [
    { to: '/student', label: 'Overview', end: true },
    { to: '/student/quizzes', label: 'Available quizzes', matchPrefix: '/student/quizzes' },
    { to: '/student/results', label: 'Results', matchPrefix: '/student/results' },
  ],
}

export default function DashboardLayout({ title, children }) {
  const { user, logout } = useAuth()
  const location = useLocation()
  const links = linksByRole[user.role] || []

  return (
    <div className="min-h-screen bg-paper">
      <header className="border-b border-rule bg-ink text-card">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4">
          <div>
            <p className="font-serif text-lg">Online MCQ Examination System</p>
            <p className="text-sm text-card/70">{title}</p>
          </div>
          <div className="flex items-center gap-4">
            <div className="text-right">
              <p className="text-sm font-semibold">{user.full_name}</p>
              <p className="text-xs uppercase tracking-wide text-card/70">
                {user.username} · {user.role}
              </p>
            </div>
            <button
              type="button"
              onClick={logout}
              className="rounded border border-card/30 px-3 py-1.5 text-sm hover:bg-card/10"
            >
              Sign out
            </button>
          </div>
        </div>
      </header>

      <div className="mx-auto grid max-w-6xl gap-6 px-4 py-6 md:grid-cols-[220px_1fr]">
        <aside className="h-fit rounded-xl border border-rule bg-card p-4">
          <p className="mb-3 text-xs font-semibold uppercase tracking-wider text-sea">
            Menu
          </p>
          <nav className="flex flex-col gap-1">
            {links.map((link) => (
              <NavLink
                key={link.label}
                to={link.to}
                end={Boolean(link.end)}
                className={({ isActive }) => {
                  const active = isActive || (link.matchPrefix && location.pathname.startsWith(link.matchPrefix))
                  return `rounded px-3 py-2 text-sm hover:bg-paper ${active ? 'bg-paper font-semibold text-sea' : ''}`
                }}
              >
                {link.label}
              </NavLink>
            ))}
          </nav>
        </aside>
        <main>{children}</main>
      </div>
    </div>
  )
}
