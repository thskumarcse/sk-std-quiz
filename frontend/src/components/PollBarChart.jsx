const BAR_COLORS = ['#1f4e5f', '#9a3412', '#2f6f4e', '#8a5a2b', '#3d4f8a', '#6d3f62', '#1f6f78', '#7a4632']

export default function PollBarChart({ options = [], responses = 0 }) {
  const maxCount = Math.max(1, ...options.map((option) => option.count || 0))

  return (
    <div className="rounded-2xl border border-rule bg-paper p-4">
      <div className="mb-4 flex items-end justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-sea">Poll result</p>
          <p className="mt-1 text-sm text-ink/70">
            {responses} response{responses === 1 ? '' : 's'}
          </p>
        </div>
      </div>
      <div className="grid gap-4">
        {options.map((option, index) => {
          const count = option.count || 0
          const percentage = option.percentage || 0
          const width = count ? `${Math.max(12, (count / maxCount) * 100)}%` : '0%'
          const color = BAR_COLORS[index % BAR_COLORS.length]
          return (
            <div key={option.id}>
              <div className="mb-1.5 flex items-baseline justify-between gap-3 text-sm">
                <p className="min-w-0 font-medium">
                  <span className="mr-2 inline-flex h-6 w-6 items-center justify-center rounded-full text-xs font-semibold text-card" style={{ background: color }}>
                    {option.label}
                  </span>
                  {option.option_text}
                </p>
                <p className="shrink-0 tabular-nums text-ink/70">
                  {count} · {percentage}%
                </p>
              </div>
              <div className="h-9 overflow-hidden rounded-full bg-card shadow-inner">
                <div
                  className={`flex h-full items-center justify-end rounded-full text-xs font-semibold text-card transition-[width] duration-500 ${count ? 'pr-3' : ''}`}
                  style={{ width, background: `linear-gradient(90deg, ${color}, ${color}cc)` }}
                >
                  {count > 0 ? `${percentage}%` : ''}
                </div>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
