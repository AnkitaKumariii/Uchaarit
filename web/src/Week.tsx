import type { Day } from './memory'

export function Week({ days }: { days: Day[] }) {
  const done = days.filter(({ is }) => is === 'done').length
  return (
    <ol className="week" role="img" aria-label={`You talked on ${done} of the last 7 days`}>
      {days.map(({ day, is }) => (
        <li key={day} data-is={is}>
          {'SMTWTFS'[(day + 4) % 7] /* Day 0 was a Thursday. */}
        </li>
      ))}
    </ol>
  )
}
