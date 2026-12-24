import { useState } from 'react'
import { type Answer, type Fix, type Mode, type Turn, useConversation } from './useConversation'
import { VoiceLine } from './VoiceLine'

const STATUS: Record<Turn, string> = {
  connecting: 'Connecting',
  speaking: 'Coach is talking',
  listening: 'Your turn. Take your time.',
  thinking: 'Coach is thinking',
}

export default function App() {
  const talk = useConversation()
  if (!talk.mode) return <Start message={talk.ending} onStart={talk.start} />

  const { view } = talk
  const latest = view.answers.at(-1)

  return (
    <main className="talk" data-turn={view.turn}>
      <header>
        <p className="status" role="status">
          {STATUS[view.turn]}
        </p>
        <button className="quiet" onClick={() => talk.stop()}>
          End
        </button>
      </header>

      <section className="stage">
        <p className="coach">{view.coach}</p>
        <VoiceLine level={talk.level} />
        <div className="you">
          <p>{view.you}</p>
          {view.hint && <Hint text={view.hint} carryOn={!!view.you} />}
        </div>
        <button className="done" onClick={talk.done} disabled={view.turn !== 'listening' || !view.you}>
          I'm done
        </button>
        {view.notice && (
          <p className="notice" role="alert">
            {view.notice} {view.you && `Your answer is still here, so press "I'm done" to retry.`}
          </p>
        )}
      </section>

      {latest?.fix && <OneFix fix={latest.fix} />}
      <Details answers={view.answers} />
    </main>
  )
}

function Start({ message, onStart }: { message: string; onStart: (mode: Mode) => void }) {
  return (
    <main className="start">
      <h1>Uchaarit</h1>
      <p className="lead">Speak English with a coach who lets you finish.</p>
      {message && (
        <p className="notice" role="alert">
          {message}
        </p>
      )}
      <nav aria-label="Choose a conversation">
        <button onClick={() => onStart('everyday')}>Everyday chat</button>
        <button onClick={() => onStart('interview')}>Job interview</button>
      </nav>
      <p className="small">
        Your browser will ask to use the microphone. Your voice is sent to Sarvam to be understood, and this app does
        not save it.
      </p>
    </main>
  )
}

function Hint({ text, carryOn }: { text: string; carryOn: boolean }) {
  return (
    <p className="hint">
      {carryOn ? 'You could go on with' : 'You could start with'}: <em>{text}</em>
    </p>
  )
}

function OneFix({ fix }: { fix: Fix }) {
  return (
    <aside className="fix" aria-label="One thing to fix">
      <p>
        <s>{fix.said}</s> <strong>{fix.better}</strong>
      </p>
      <p className="small">{fix.why}</p>
    </aside>
  )
}

/** For testing only. This will not be in the real app. */
function Details({ answers }: { answers: Answer[] }) {
  const [open, setOpen] = useState(false)
  if (!answers.length) return null

  return (
    <footer>
      <button className="quiet" aria-expanded={open} onClick={() => setOpen(!open)}>
        {open ? 'Hide test details' : 'Show test details'}
      </button>
      {open && (
        <ol className="details">
          {answers.toReversed().map(({ id, text, delivery, replySeconds, fix }) => (
            <li key={id}>
              <p>{text}</p>
              <p className="small">
                {delivery
                  ? `${delivery.seconds}s, ${delivery.words} words, ${delivery.long_pauses} long pauses (longest ${delivery.longest_pause}s), ${delivery.words_between_pauses} words between pauses, ${delivery.fillers} fillers. `
                  : 'Sarvam sent no word times. '}
                {replySeconds !== null && `Coach replied after ${replySeconds}s. `}
                {fix === undefined ? 'Fix not ready yet.' : fix === null && 'Nothing to fix.'}
              </p>
            </li>
          ))}
        </ol>
      )}
    </footer>
  )
}
