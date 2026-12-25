import { Navigate, Route, Routes } from 'react-router-dom'
import ProtectedRoute from './components/ProtectedRoute'
import { useAuth } from './context/AuthContext'
import AdminDashboard from './pages/AdminDashboard'
import Administration from './pages/Administration'
import FacultyDashboard from './pages/FacultyDashboard'
import Login from './pages/Login'
import QuestionBank from './pages/QuestionBank'
import QuestionEditor from './pages/QuestionEditor'
import ExamPage from './pages/ExamPage'
import InteractiveEditor from './pages/InteractiveEditor'
import InteractiveJoin from './pages/InteractiveJoin'
import InteractiveList from './pages/InteractiveList'
import InteractivePresent from './pages/InteractivePresent'
import QuizEditor from './pages/QuizEditor'
import QuizList from './pages/QuizList'
import QuizResults from './pages/QuizResults'
import SemesterReports from './pages/SemesterReports'
import StudentDashboard from './pages/StudentDashboard'
import StudentQuizzes from './pages/StudentQuizzes'
import StudentResultDetail from './pages/StudentResultDetail'
import StudentResults from './pages/StudentResults'

function HomeRedirect() {
  const { user, loading } = useAuth()
  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center text-sea">
        Loading…
      </div>
    )
  }
  if (!user) {
    return <Navigate to="/login" replace />
  }
  return <Navigate to={`/${user.role}`} replace />
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<HomeRedirect />} />
      <Route path="/login" element={<Login />} />
      <Route path="/join/:code" element={<InteractiveJoin />} />
      <Route
        path="/admin"
        element={(
          <ProtectedRoute roles={['admin']}>
            <AdminDashboard />
          </ProtectedRoute>
        )}
      />
      <Route
        path="/admin/administration"
        element={<Navigate to="/admin/administration/schools" replace />}
      />
      <Route
        path="/admin/administration/:tab"
        element={(
          <ProtectedRoute roles={['admin']}>
            <Administration />
          </ProtectedRoute>
        )}
      />
      <Route
        path="/admin/questions"
        element={(
          <ProtectedRoute roles={['admin']}>
            <QuestionBank />
          </ProtectedRoute>
        )}
      />
      <Route
        path="/admin/questions/new"
        element={(
          <ProtectedRoute roles={['admin']}>
            <QuestionEditor />
          </ProtectedRoute>
        )}
      />
      <Route
        path="/admin/questions/:questionId/edit"
        element={(
          <ProtectedRoute roles={['admin']}>
            <QuestionEditor />
          </ProtectedRoute>
        )}
      />
      <Route
        path="/admin/quizzes"
        element={(
          <ProtectedRoute roles={['admin']}>
            <QuizList />
          </ProtectedRoute>
        )}
      />
      <Route
        path="/admin/quizzes/new"
        element={(
          <ProtectedRoute roles={['admin']}>
            <QuizEditor />
          </ProtectedRoute>
        )}
      />
      <Route
        path="/admin/quizzes/:quizId/edit"
        element={(
          <ProtectedRoute roles={['admin']}>
            <QuizEditor />
          </ProtectedRoute>
        )}
      />
      <Route
        path="/admin/quizzes/:quizId/results"
        element={(
          <ProtectedRoute roles={['admin']}>
            <QuizResults />
          </ProtectedRoute>
        )}
      />
      <Route
        path="/admin/reports"
        element={(
          <ProtectedRoute roles={['admin']}>
            <SemesterReports />
          </ProtectedRoute>
        )}
      />
      <Route
        path="/admin/interactive"
        element={(
          <ProtectedRoute roles={['admin']}>
            <InteractiveList />
          </ProtectedRoute>
        )}
      />
      <Route
        path="/admin/interactive/new"
        element={(
          <ProtectedRoute roles={['admin']}>
            <InteractiveEditor />
          </ProtectedRoute>
        )}
      />
      <Route
        path="/admin/interactive/:quizId/edit"
        element={(
          <ProtectedRoute roles={['admin']}>
            <InteractiveEditor />
          </ProtectedRoute>
        )}
      />
      <Route
        path="/admin/interactive/:quizId/present"
        element={(
          <ProtectedRoute roles={['admin']}>
            <InteractivePresent />
          </ProtectedRoute>
        )}
      />
      <Route
        path="/faculty"
        element={(
          <ProtectedRoute roles={['faculty']}>
            <FacultyDashboard />
          </ProtectedRoute>
        )}
      />
      <Route
        path="/faculty/questions"
        element={(
          <ProtectedRoute roles={['faculty']}>
            <QuestionBank />
          </ProtectedRoute>
        )}
      />
      <Route
        path="/faculty/questions/new"
        element={(
          <ProtectedRoute roles={['faculty']}>
            <QuestionEditor />
          </ProtectedRoute>
        )}
      />
      <Route
        path="/faculty/questions/:questionId/edit"
        element={(
          <ProtectedRoute roles={['faculty']}>
            <QuestionEditor />
          </ProtectedRoute>
        )}
      />
      <Route
        path="/faculty/quizzes"
        element={(
          <ProtectedRoute roles={['faculty']}>
            <QuizList />
          </ProtectedRoute>
        )}
      />
      <Route
        path="/faculty/quizzes/new"
        element={(
          <ProtectedRoute roles={['faculty']}>
            <QuizEditor />
          </ProtectedRoute>
        )}
      />
      <Route
        path="/faculty/quizzes/:quizId/edit"
        element={(
          <ProtectedRoute roles={['faculty']}>
            <QuizEditor />
          </ProtectedRoute>
        )}
      />
      <Route
        path="/faculty/quizzes/:quizId/results"
        element={(
          <ProtectedRoute roles={['faculty']}>
            <QuizResults />
          </ProtectedRoute>
        )}
      />
      <Route
        path="/faculty/reports"
        element={(
          <ProtectedRoute roles={['faculty']}>
            <SemesterReports />
          </ProtectedRoute>
        )}
      />
      <Route
        path="/faculty/interactive"
        element={(
          <ProtectedRoute roles={['faculty']}>
            <InteractiveList />
          </ProtectedRoute>
        )}
      />
      <Route
        path="/faculty/interactive/new"
        element={(
          <ProtectedRoute roles={['faculty']}>
            <InteractiveEditor />
          </ProtectedRoute>
        )}
      />
      <Route
        path="/faculty/interactive/:quizId/edit"
        element={(
          <ProtectedRoute roles={['faculty']}>
            <InteractiveEditor />
          </ProtectedRoute>
        )}
      />
      <Route
        path="/faculty/interactive/:quizId/present"
        element={(
          <ProtectedRoute roles={['faculty']}>
            <InteractivePresent />
          </ProtectedRoute>
        )}
      />
      <Route
        path="/student"
        element={(
          <ProtectedRoute roles={['student']}>
            <StudentDashboard />
          </ProtectedRoute>
        )}
      />
      <Route
        path="/student/quizzes"
        element={(
          <ProtectedRoute roles={['student']}>
            <StudentQuizzes />
          </ProtectedRoute>
        )}
      />
      <Route
        path="/student/attempts/:attemptId"
        element={(
          <ProtectedRoute roles={['student']}>
            <ExamPage />
          </ProtectedRoute>
        )}
      />
      <Route
        path="/student/results"
        element={(
          <ProtectedRoute roles={['student']}>
            <StudentResults />
          </ProtectedRoute>
        )}
      />
      <Route
        path="/student/results/:attemptId"
        element={(
          <ProtectedRoute roles={['student']}>
            <StudentResultDetail />
          </ProtectedRoute>
        )}
      />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
