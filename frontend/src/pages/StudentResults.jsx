import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import DashboardLayout from '../components/DashboardLayout'
import api, { getErrorMessage } from '../services/api'

export default function StudentResults() {
  const [results, setResults] = useState([])
  const [error, setError] = useState('')

  useEffect(() => {
    api.get('/student/results/')
      .then((response) => setResults(response.data.results))
      .catch((err) => setError(getErrorMessage(err, 'Could not load results.')))
  }, [])

  return (
    <DashboardLayout title="Results">
      <section className="rounded-xl border border-rule bg-card p-6">
        <h1 className="font-serif text-3xl">Results</h1>
        <p className="mt-2 text-ink/70">
          Scores appear here after the quiz creator publishes the results.
        </p>
        {error && <p className="mt-4 rounded bg-accent/10 px-3 py-2 text-sm text-accent">{error}</p>}
      </section>

      <div className="mt-6 grid gap-4">
        {results.length === 0 ? (
          <p className="rounded-xl border border-rule bg-card p-5 text-sm text-ink/70">
            No published results are available yet.
          </p>
        ) : (
          results.map((result) => (
            <article key={result.attempt_id} className="rounded-xl border border-rule bg-card p-5">
              <p className="text-xs uppercase tracking-wide text-sea">{result.subject_code}</p>
              <h2 className="font-semibold">{result.quiz_title}</h2>
              <p className="mt-2 text-sm text-ink/70">
                Score {result.score} / {result.max_score} · {result.percentage}%
              </p>
              <Link
                to={`/student/results/${result.attempt_id}`}
                className="mt-4 inline-block text-sm text-sea underline"
              >
                Review answers
              </Link>
            </article>
          ))
        )}
      </div>
    </DashboardLayout>
  )
}
