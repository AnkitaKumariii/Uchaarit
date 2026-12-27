import { useState } from 'react'
import { Mascot } from './Mascot'
import { forget, isNew, next, type Phrase, streak } from './memory'
import type { Place } from './places'
import { inSentence } from './sentences'
import { useSoundSets } from './sounds'
import type { Mode, Options } from './useConversation'

const LONG = 32 // Letters. A longer sentence gets a smaller heading.

type Props = {
  left: string // How many chats they have left.
  doneToday: boolean // They have none left until tomorrow.
  canChallenge: boolean
  onStart: (mode: Mode, options?: Options) => void
  onWelcome: () => void
  onOpen: (place: Place) => void
}

/** One question and one button. Everything else is a quiet line below. */
export function Home({ left, doneToday, canChallenge, onStart, onWelcome, onOpen }: Props) {
  const sounds = useSoundSets().length > 0
  const phrase = doneToday ? undefined : next()
  const { days, covered } = streak()
  const about = [days > 0 && `${days}-day streak`, left].filter(Boolean).join(' · ')

  const others: Partial<Record<Place, string>> = {
    ...(phrase && { everyday: 'Everyday chat' }),
    interview: 'Job interview',
    standup: 'Daily standup',
    challenge: '45s talk',
    ...(sounds && { sounds: 'Pronunciation' }),
    modes: 'All modes',
  }

  return (
    <section className="hero">
      <Mascot />
      {about && <p className="now">{about}</p>}
      {doneToday ? (
        <>
          <h1>You've used all your chats for today.</h1>
          <p>{canChallenge ? 'You can still speak for 45 seconds. New chats come tomorrow.' : 'Come back tomorrow!'}</p>
          {canChallenge && (
            <button className="main" data-feel="happy" onClick={() => onOpen('challenge')}>
              Speak for 45 seconds
            </button>
          )}
        </>
      ) : isNew() ? (
        <>
          <h1>Speak English with a coach who lets you finish.</h1>
          <p>Answer one easy question, get one thing to improve, and say it again. It takes about 90 seconds.</p>
          <button className="main" data-feel="happy" onClick={onWelcome}>
            Start speaking
          </button>
        </>
      ) : phrase ? (
        <>
          <Practise phrase={phrase} />
          <button className="main" data-feel="happy" onClick={() => onStart(phrase.mode, { phrase })}>
            Start speaking
          </button>
        </>
      ) : (
        <>
          <h1>Ready for one easy question?</h1>
          <p>Talk about your day, your plans or anything you like. Pause when you need to think.</p>
          <button className="main" data-feel="happy" onClick={() => onStart('everyday')}>
            Start speaking
          </button>
        </>
      )}
      {covered && <p className="small">You missed yesterday, but your streak is safe.</p>}
      <nav className="jump" aria-label="Other ways to practise">
        <span>Or jump to:</span>
        {(Object.keys(others) as Place[]).map((place) => (
          <button key={place} className="link" onClick={() => onOpen(place)}>
            {others[place]}
          </button>
        ))}
      </nav>
    </section>
  )
}

const withoutStop = (sentence: string) => sentence.replace(/[.?!]+$/, '')

/** Their own sentence put right, which comes back in a new question. */
function Practise({ phrase: { said, better, aloud } }: { phrase: Phrase }) {
  const [before, right, after] = inSentence(better, aloud) ?? ['', withoutStop(aloud), '']
  const saidBefore = after || before ? `${before}${said}${after}` : said
  const first = (text: string) => text[0].toUpperCase() + text.slice(1)
  return (
    <>
      <h1 data-long={aloud.length > LONG}>
        Ready to practise “{before && first(before)}
        <mark>{before ? right : first(right)}</mark>
        {withoutStop(after)}”?
      </h1>
      <p>
        You said “{first(withoutStop(saidBefore))}”. The coach asks you something new, so you can say it the better way.
      </p>
    </>
  )
}

/** Their phrases and their streak are gone for good after this, so it asks once more. */
export function Forget({ onForget }: { onForget: () => void }) {
  const [asking, setAsking] = useState(false)
  if (!next() && !streak().days) return null
  if (!asking)
    return (
      <button className="link" data-feel="worried" onClick={() => setAsking(true)}>
        Forget my phrases and streak
      </button>
    )
  return (
    <span className="sure">
      Forget them for good?
      <button
        className="link"
        data-feel="worried"
        onClick={() => {
          forget()
          setAsking(false)
          onForget()
        }}
      >
        Forget them
      </button>
      <button className="link" autoFocus onClick={() => setAsking(false)}>
        Keep them
      </button>
    </span>
  )
}
