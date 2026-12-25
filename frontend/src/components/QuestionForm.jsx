import { useMemo, useState } from 'react'

const LABELS = ['A', 'B', 'C', 'D']

function emptyOptions() {
  return LABELS.map((label) => ({ label, option_text: '' }))
}

export default function QuestionForm({ subjects, initialValue, submitLabel, onSubmit, busy }) {
  const starting = useMemo(() => {
    if (!initialValue) {
      return {
        subject_id: subjects[0]?.id || '',
        question_text: '',
        difficulty: 'medium',
        marks: 1,
        correct_label: 'A',
        options: emptyOptions(),
      }
    }
    const correct = initialValue.options.find((option) => option.is_correct)
    return {
      subject_id: initialValue.subject,
      question_text: initialValue.question_text,
      difficulty: initialValue.difficulty,
      marks: initialValue.marks,
      correct_label: correct?.label || 'A',
      options: LABELS.map((label) => {
        const match = initialValue.options.find((option) => option.label === label)
        return { label, option_text: match?.option_text || '' }
      }),
    }
  }, [initialValue, subjects])

  const [form, setForm] = useState(starting)

  function updateOption(label, option_text) {
    setForm((current) => ({
      ...current,
      options: current.options.map((option) => (
        option.label === label ? { ...option, option_text } : option
      )),
    }))
  }

  function handleSubmit(event) {
    event.preventDefault()
    onSubmit({
      ...form,
      subject_id: Number(form.subject_id),
      marks: Number(form.marks),
    })
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4 rounded-xl border border-rule bg-card p-6">
      <label className="block text-sm font-medium">
        Subject
        <select
          className="mt-1 w-full rounded border border-rule bg-paper px-3 py-2"
          value={form.subject_id}
          onChange={(event) => setForm({ ...form, subject_id: event.target.value })}
          required
        >
          {subjects.map((subject) => (
            <option key={subject.id} value={subject.id}>
              {subject.code} · {subject.name}
            </option>
          ))}
        </select>
      </label>

      <label className="block text-sm font-medium">
        Question
        <textarea
          className="mt-1 min-h-28 w-full rounded border border-rule bg-paper px-3 py-2"
          value={form.question_text}
          onChange={(event) => setForm({ ...form, question_text: event.target.value })}
          required
        />
      </label>

      <div className="grid gap-4 md:grid-cols-2">
        <label className="block text-sm font-medium">
          Difficulty
          <select
            className="mt-1 w-full rounded border border-rule bg-paper px-3 py-2"
            value={form.difficulty}
            onChange={(event) => setForm({ ...form, difficulty: event.target.value })}
          >
            <option value="easy">Easy</option>
            <option value="medium">Medium</option>
            <option value="hard">Hard</option>
          </select>
        </label>
        <label className="block text-sm font-medium">
          Marks
          <input
            type="number"
            min="1"
            max="100"
            className="mt-1 w-full rounded border border-rule bg-paper px-3 py-2"
            value={form.marks}
            onChange={(event) => setForm({ ...form, marks: event.target.value })}
            required
          />
        </label>
      </div>

      <fieldset className="space-y-3">
        <legend className="text-sm font-medium">Options and correct answer</legend>
        {form.options.map((option) => (
          <label key={option.label} className="flex items-center gap-3">
            <input
              type="radio"
              name="correct_label"
              checked={form.correct_label === option.label}
              onChange={() => setForm({ ...form, correct_label: option.label })}
            />
            <span className="w-6 font-semibold">{option.label}</span>
            <input
              className="flex-1 rounded border border-rule bg-paper px-3 py-2"
              value={option.option_text}
              onChange={(event) => updateOption(option.label, event.target.value)}
              required
            />
          </label>
        ))}
      </fieldset>

      <button
        type="submit"
        disabled={busy || subjects.length === 0}
        className="rounded bg-sea px-4 py-2 font-semibold text-card disabled:opacity-60"
      >
        {submitLabel}
      </button>
    </form>
  )
}
