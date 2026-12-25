import { useCallback, useState } from 'react'
import { useAccount } from './account'
import { countFreeChat } from './freeChats'
import { LastAnswer } from './LastAnswer'
import { nameOf } from './languages'
import { OwnLanguage } from './OwnLanguage'
import { Start } from './Start'
import { type Answer, type Turn, type View, useConversation } from './useConversation'
import { VoiceLine } from './VoiceLine'

const STATUS: Record<Turn, string> = {
  connecting: 'Connecting',
  speaking: 'Coach is talking',
  listening: 'Your turn. Take your time.',
  thinking: 'Coach is thinking',
}

export default function App() {
  const people = useAccount()
  const visitor = people.registration !== null && !people.account
  const onFirstAnswer = useCallback(() => {
    if (visitor) countFreeChat()
  }, [visitor])
  const talk = useConversation(onFirstAnswer)
  if (!talk.mode) return <Start message={talk.ending} people={people} onStart={talk.start} />

  const { view } = talk
  const latest = view.answers.at(-1)
  const listening = view.turn === 'listening'
  const idle = listening && !view.you

  return (
    <main className="talk" data-turn={view.turn}>
      <header>
        <p className="status" role="status">
          {listening ? yourTurn(view) : STATUS[view.turn]}
        </p>
        <button className="quiet" onClick={() => talk.stop()}>
          End
        </button>
      </header>

      <section className="stage">
        <div className="coach">
          {view.said && <p className="said">{view.said}</p>}
          <p>{(view.turn !== 'speaking' && view.again) || view.coach}</p>
        </div>
        <VoiceLine level={talk.level} />
        <div className="you">
          <p>{view.you}</p>
          {view.hint ? (
            <Hint text={view.hint} carryOn={!!view.you} />
          ) : (
            view.starters.length > 0 && !view.language && !view.said && <Starters texts={view.starters} />
          )}
        </div>
        {view.comparing && idle ? (
          <button className="main" onClick={talk.skip}>
            Keep talking
          </button>
        ) : (view.again || view.language) && idle ? (
          <button className="quiet" onClick={talk.skip}>
            {view.again ? 'Skip this' : 'Back to English'}
          </button>
        ) : (
          <button className="done" onClick={talk.done} disabled={!listening || !view.you}>
            I'm done
          </button>
        )}
        <OwnLanguage disabled={!listening || !!view.again || !!view.language || view.comparing} onChoose={talk.sayIn} />
        {view.notice && (
          <p className="notice" role="alert">
            {view.notice} {view.you && `Your answer is still here, so press "I'm done" to retry.`}
          </p>
        )}
      </section>

      {latest && (
        <LastAnswer
          key={latest.number}
          answer={latest}
          again={view.again !== null}
          canAct={idle || view.turn === 'speaking'}
          canPlay={idle}
          playBoth={view.comparing}
          onAgain={talk.again}
          onPlaying={talk.setDeaf}
        />
      )}
      <Details answers={view.answers} />
    </main>
  )
}

function yourTurn({ again, language, said, comparing }: View): string {
  if (comparing) return 'Hear the difference.'
  if (language) return `Say it in ${nameOf(language)}. Take your time.`
  if (said) return 'Now you say it. Take your time.'
  return again ? 'Say it again. Take your time.' : STATUS.listening
}

function Starters({ texts }: { texts: string[] }) {
  return (
    <p className="hint starters">
      You could start with:
      {texts.map((text) => (
        <em key={text}>{text}</em>
      ))}
    </p>
  )
}

function Hint({ text, carryOn }: { text: string; carryOn: boolean }) {
  return (
    <p className="hint">
      {carryOn ? 'You could go on with' : 'You could start with'}: <em>{text}</em>
    </p>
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
          {answers.toReversed().map(({ number, first: { text, delivery }, replySeconds, fix }) => (
            <li key={number}>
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
