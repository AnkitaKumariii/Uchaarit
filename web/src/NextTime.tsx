import { inSentence } from './sentences'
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
            {days}-day streak{covered && '. You missed yesterday, but your streak is safe.'}
          </p>
        </div>
      )}
      <div className="returns">
        {phrase ? (
          <Returning phrase={phrase} />
        ) : (
          <p className="question">Answer one question a day to keep your streak.</p>
        )}
      </div>
      <div className="choices">
        {phrase && onTry && (
          <button className="main" data-feel="happy" onClick={() => onTry(phrase)}>
            Try it now
          </button>
        )}
        <button
          className="quiet"
          data-feel="worried"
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

/** Their own sentence put right, and how they said it. */
function Returning({ phrase: { said, better, aloud, due } }: { phrase: Phrase }) {
  const [before, right, after] = inSentence(better, aloud) ?? ['', aloud, '']
  return (
    <>
      <p>Practise this {when(due - today())}</p>
      <p className="question">
        {before}
        <mark>{right}</mark>
        {after}
      </p>
      <p className="before">
        <span>You said</span> {right === aloud ? said : `${before}${said}${after}`}
      </p>
    </>
  )
}

function when(days: number): string {
  if (days <= 0) return 'today'
  return days === 1 ? 'tomorrow' : `in ${days} days`
}
