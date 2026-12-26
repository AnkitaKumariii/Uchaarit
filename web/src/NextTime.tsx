import { type Day, forget, next, type Phrase, streak, today, week } from './memory'

/** Why to come back: the streak, and the mistake that returns in a new question. */
export function NextTime({ onTry, onForget }: { onTry?: (phrase: Phrase) => void; onForget: () => void }) {
  const phrase = next()
  const { days, covered } = streak()
  if (!phrase && !days) return null

  const lately = days > 0 && week()
  return (
    <section className="next" aria-label="Next time">
      {days > 0 && (
        <div className="streak">
          {lately && <Week days={lately} />}
          <p>
            {days}-day streak{covered && '. You missed yesterday, and it is covered.'}
          </p>
        </div>
      )}
      <div className="returns">
        {phrase ? (
          <>
            <p className="question">
              {when(phrase.due - today())}, a new question to practise <mark>{phrase.better}</mark>
            </p>
            <p className="before">
              <span>You said</span> {phrase.said}
            </p>
          </>
        ) : (
          <p className="question">One spoken answer a day keeps your streak.</p>
        )}
      </div>
      <div className="choices">
        {phrase && onTry && (
          <button className="main" onClick={() => onTry(phrase)}>
            Try it now
          </button>
        )}
        <button
          className="quiet"
          onClick={() => {
            forget()
            onForget()
          }}
        >
          Forget my phrases and streak
        </button>
      </div>
    </section>
  )
}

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

function when(days: number): string {
  if (days <= 0) return 'Today'
  return days === 1 ? 'Tomorrow' : `In ${days} days`
}
