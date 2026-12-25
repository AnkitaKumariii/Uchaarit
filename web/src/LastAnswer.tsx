import { useEffect, useRef, useState } from 'react'
import type { Answer, Delivery, Take } from './useConversation'

type Props = {
  answer: Answer
  again: boolean // They are saying it again right now.
  canAct: boolean // Not while the learner is talking or the coach is thinking.
  canPlay: boolean
  onAgain: () => void
  onPlaying: (playing: boolean) => void
}

/** The one thing to fix in the last answer, and the two takes once there are two. */
export function LastAnswer({ answer, again, canAct, canPlay, onAgain, onPlaying }: Props) {
  const { fix, first, second, fixed, recalled } = answer
  if (fix === undefined && !second && !recalled) return null

  return (
    <section className="last" aria-label="Your last answer">
      {recalled && <p className="recalled">You got last time's phrase right.</p>}
      {fix ? (
        <div>
          <p className="fix">
            {fix.said ? <s>{fix.said}</s> : 'You could say:'} <strong>{fix.better}</strong>
          </p>
          <p className="small">{second && fixed ? 'You said it the better way this time.' : fix.why}</p>
        </div>
      ) : (
        fix === null && !recalled && <p>Nothing to fix there.</p>
      )}
      {second && <Takes first={first} second={second} canPlay={canPlay} onPlaying={onPlaying} />}
      {!again && (
        <button onClick={onAgain} disabled={!canAct}>
          {second ? 'Try once more' : 'Say it again'}
        </button>
      )}
    </section>
  )
}

const MEASURES: [string, (d: Delivery) => number][] = [
  ['Long pauses', (d) => d.long_pauses],
  ['Words between pauses', (d) => d.words_between_pauses],
]

type TakesProps = { first: Take; second: Take } & Pick<Props, 'canPlay' | 'onPlaying'>

function Takes({ first, second, canPlay, onPlaying }: TakesProps) {
  const [playing, setPlaying] = useState<string | null>(null)
  const audio = useRef<HTMLAudioElement>(null)
  const current = canPlay ? playing : null

  useEffect(() => {
    const element = audio.current
    if (!current || !element) return
    onPlaying(true)
    element.src = current
    element.play().catch(() => setPlaying(null))
    return () => {
      element.pause()
      onPlaying(false)
    }
  }, [current, onPlaying])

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
                    aria-label={`${current === take.audio ? 'Stop' : 'Play'} take ${i + 1}`}
                    onClick={() => setPlaying(current === take.audio ? null : take.audio)}
                  >
                    <span aria-hidden="true">{current === take.audio ? '■' : '▶'}</span> Take {i + 1}
                  </button>
                ) : (
                  `Take ${i + 1}`
                )}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {first.delivery &&
            second.delivery &&
            MEASURES.map(([name, of]) => (
              <tr key={name}>
                <th scope="row">{name}</th>
                <td>{of(first.delivery!)}</td>
                <td>{of(second.delivery!)}</td>
              </tr>
            ))}
        </tbody>
      </table>
      <audio ref={audio} onEnded={() => setPlaying(null)} />
    </div>
  )
}
