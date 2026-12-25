import { forget, next, type Phrase, streak, today } from './memory'

/** Why to come back: the streak, and the mistake that returns in a new question. */
export function NextTime({ onTry, onForget }: { onTry?: (phrase: Phrase) => void; onForget: () => void }) {
  const phrase = next()
  const { days, covered } = streak()
  if (!phrase && !days) return null

  const wait = phrase ? phrase.due - today() : 0
  return (
    <section className="next" aria-label="Next time">
      {days > 0 && (
        <p className="streak">
          {days}-day streak{covered && '. You missed yesterday, and it is covered.'}
        </p>
      )}
      {phrase && (
        <p className="question">
          {when(wait)}, a new question to practise <mark>{phrase.better}</mark>
        </p>
      )}
      <div>
        {phrase && wait > 0 && onTry && (
          <button onClick={() => onTry(phrase)}>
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

function when(days: number): string {
  if (days <= 0) return 'Today'
  return days === 1 ? 'Tomorrow' : `In ${days} days`
}
