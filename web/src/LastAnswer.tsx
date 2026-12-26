import { useEffect, useRef, useState } from 'react'
import { LanguageSelect } from './LanguageSelect'
import { nameOf } from './languages'
import type { Answer, Delivery, Take } from './useConversation'

const NAMES = ['Before', 'After'] as const
export type TakeName = (typeof NAMES)[number]

type Props = {
  answer: Answer
  fixing: boolean // They are putting the mistake right themselves, so do not show the answer.
  again: boolean // They are saying it again right now.
  canAct: boolean // Not while the learner is talking or the coach is thinking.
  canPlay: boolean
  playBoth: boolean // One after the other, without a tap.
  language: string // Theirs. Empty until they pick one.
  onExplain: (language: string) => void
  onAgain: () => void
  onPlaying: (take: TakeName | null) => void
  onHeardBoth: () => void // Or there was nothing to play. The coach is waiting for this.
}

/** The one thing to fix in the last answer, and the two takes once there are two. */
export function LastAnswer({ answer, fixing, again, canAct, canPlay, playBoth, language, onExplain, onAgain, onPlaying, onHeardBoth }: Props) {
  const { explained, fix, first, second, fixed, recalled, selfFixed, advice } = answer
  if (fixing || (fix === undefined && !advice && !second && !recalled)) return null

  return (
    <section className="last" aria-label="Your last answer">
      {recalled && <p className="recalled">You got last time's phrase right.</p>}
      {advice && (
        <div>
          <p className="fix">Make the answer stronger</p>
          <p className="small">{advice}</p>
        </div>
      )}
      {fix ? (
        <div>
          <p className="fix">
            {fix.said ? <s>{fix.said}</s> : 'You could say:'} <mark>{fix.better}</mark>
          </p>
          <p className="small">
            {second && fixed ? 'You said it the better way this time.' : selfFixed ? `You fixed it yourself. ${fix.why}` : fix.why}
          </p>
        </div>
      ) : (
        fix === null && !recalled && <p>{answer.small ? 'Only a small slip there. You will see it in your report.' : 'Nothing to fix there.'}</p>
      )}
      {(fix || advice) && <Explain explained={explained} mine={language} onExplain={onExplain} />}
      {second && (
        <Takes
          key={`${second.audio} ${playBoth}`}
          first={first}
          second={second}
          canPlay={canPlay}
          playBoth={playBoth}
          onPlaying={onPlaying}
          onHeardBoth={onHeardBoth}
        />
      )}
      {!again && !advice && (
        <button onClick={onAgain} disabled={!canAct}>
          {second ? 'Try once more' : 'Say it again'}
        </button>
      )}
    </section>
  )
}

type ExplainProps = { explained: Answer['explained']; mine: string; onExplain: (language: string) => void }

/** The fix or the advice, explained in their language. */
function Explain({ explained, mine, onExplain }: ExplainProps) {
  if (explained?.text)
    return (
      <div className="explained" role="status">
        <p lang={explained.language}>{explained.text}</p>
        <LanguageSelect label="Explain it in another language" value={explained.language} onChoose={onExplain} />
      </div>
    )
  if (explained?.text === null)
    return (
      <p className="small" role="status">
        Explaining in {nameOf(explained.language)}
      </p>
    )
  return (
    <div className="explain">
      {explained && <p className="small">That did not work.</p>}
      {mine ? (
        <button onClick={() => onExplain(mine)}>Explain in {nameOf(mine)}</button>
      ) : (
        <LanguageSelect label="Explain in my language" placeholder="Explain in my language" onChoose={onExplain} />
      )}
    </div>
  )
}

const MEASURES: [string, (d: Delivery) => number][] = [
  ['Long pauses', (d) => d.long_pauses],
  ['Words between pauses', (d) => d.words_between_pauses],
]

type TakesProps = { first: Take; second: Take } & Pick<Props, 'canPlay' | 'playBoth' | 'onPlaying' | 'onHeardBoth'>

function Takes({ first, second, canPlay, playBoth, onPlaying, onHeardBoth }: TakesProps) {
  const [queue, setQueue] = useState<(string | null)[]>(() => (playBoth && first.audio && second.audio ? [first.audio, second.audio] : []))
  const audio = useRef<HTMLAudioElement>(null)
  const current = canPlay ? (queue[0] ?? null) : null
  const name = current && NAMES[current === first.audio ? 0 : 1]
  const heardBoth = playBoth && canPlay && queue.length === 0

  useEffect(() => {
    const element = audio.current
    if (!current || !name || !element) return
    onPlaying(name)
    element.src = current
    element.play().catch((error: DOMException) => {
      if (error.name !== 'AbortError') setQueue([]) // It was only stopped.
    })
    return () => {
      element.pause()
      onPlaying(null)
    }
  }, [current, name, onPlaying])

  useEffect(() => {
    if (heardBoth) onHeardBoth()
  }, [heardBoth, onHeardBoth])

  return (
    <div>
      <table>
        <thead>
          <tr>
            <td />
            {[first, second].map((take, i) => (
              <th key={i} scope="col">
                {take.audio ? (
                  <button
                    className="play"
                    disabled={!canPlay}
                    aria-label={`${current === take.audio ? 'Stop' : 'Play'} ${NAMES[i].toLowerCase()}`}
                    onClick={() => setQueue(current === take.audio ? [] : [take.audio])}
                  >
                    <svg viewBox="0 0 10 10" aria-hidden="true">
                      <path d={current === take.audio ? 'M1 1h8v8H1z' : 'M1.5 0v10L10 5z'} />
                    </svg>
                    {NAMES[i]}
                  </button>
                ) : (
                  NAMES[i]
                )}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {first.delivery &&
            second.delivery &&
            // With no long pauses in either take, words between them is only a count of words.
            MEASURES.slice(0, first.delivery.long_pauses + second.delivery.long_pauses ? 2 : 1).map(([name, of]) => (
              <tr key={name}>
                <th scope="row">{name}</th>
                <td>{of(first.delivery!)}</td>
                <td>{of(second.delivery!)}</td>
              </tr>
            ))}
        </tbody>
      </table>
      <audio ref={audio} onEnded={() => setQueue((now) => now.slice(1))} />
    </div>
  )
}
