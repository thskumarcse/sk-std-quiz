import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import DashboardLayout from '../components/DashboardLayout'
import api, { getErrorMessage } from '../services/api'

export default function StudentResultDetail() {
  const { attemptId } = useParams()
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api.get(`/student/results/${attemptId}/`)
      .then((response) => setResult(response.data.result))
      .catch((err) => setError(getErrorMessage(err, 'Could not load this result.')))
  }, [attemptId])

  return (
    <DashboardLayout title="Result review">
      <section className="rounded-xl border border-rule bg-card p-6">
        <Link to="/student/results" className="text-sm text-sea underline">
          Back to results
        </Link>
        {error && <p className="mt-4 rounded bg-accent/10 px-3 py-2 text-sm text-accent">{error}</p>}
        {result && (
          <>
            <h1 className="mt-3 font-serif text-3xl">{result.quiz_title}</h1>
            <p className="mt-2 text-ink/70">
              Score {result.score} / {result.max_score} · {result.percentage}%
            </p>
          </>
        )}
      </section>

      {result && (
        <div className="mt-6 grid gap-4">
          {result.review.map((item) => (
            <article key={item.id} className="rounded-xl border border-rule bg-card p-5">
              <p className="text-sm text-ink/60">
                Question {item.order} · {item.marks_awarded} / {item.marks} mark{item.marks === 1 ? '' : 's'}
              </p>
              <h2 className="mt-2 font-semibold">{item.question_text}</h2>
              <ul className="mt-4 grid gap-2 text-sm">
                {item.options.map((option) => {
                  const selected = item.selected_label === option.label
                  return (
                    <li
                      key={option.label}
                      className={`rounded border px-3 py-2 ${
                        option.is_correct
                          ? 'border-sea bg-paper'
                          : selected
                            ? 'border-accent bg-accent/10'
                            : 'border-rule'
                      }`}
                    >
                      <span className="font-semibold">{option.label}.</span> {option.option_text}
                      {selected && <span className="ml-2 text-xs">Your answer</span>}
                      {option.is_correct && <span className="ml-2 text-xs text-sea">Correct answer</span>}
                    </li>
                  )
                })}
              </ul>
            </article>
          ))}
        </div>
      )}
    </DashboardLayout>
  )
}
