import { useEffect, useRef, useState } from 'react'
import { Correction } from './Correction'
import { kindOfFix } from './kindOfFix'
import { LanguagePicker } from './LanguagePicker'
import { nameOf, ownNameOf } from './languages'
import { BADGES } from './reports'
import type { Answer, Delivery, Doubt, InMyLanguage, Take } from './useConversation'
import { useWaves } from './useWaves'
import { Wave } from './Wave'

const NAMES = ['Before', 'After'] as const
export type TakeName = (typeof NAMES)[number]

type Props = {
  answer: Answer
  checking: boolean // The coach is still thinking.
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

const NOTHING_SHOWN: Record<Doubt, string> = {
  '': 'Nothing to fix there.',
  unchecked: 'This answer could not be checked.',
  unclear: 'I could not follow that one, but thank you for trying. Say it in any words you know.',
  unsure: 'Something here may not be right, but the coach is not sure how to fix it.',
}

/** The one thing to fix in the last answer, and the two takes once there are two. */
export function LastAnswer({ answer, checking, fixing, again, canAct, canPlay, playBoth, language, onExplain, onAgain, onPlaying, onHeardBoth }: Props) {
  const { explained, fix, first, second, fixed, feedback, recalled, selfFixed, advice, perhaps } = answer
  const kind = fix?.said && !fix.guess ? kindOfFix(fix.said, fix.better) : null
  if (fixing) return null
  if (fix === undefined && !advice && !second && !recalled) return checking && <p className="calm">Checking what you said</p>

  const sayAgain = !again && !advice && (
    <button onClick={onAgain} disabled={!canAct}>
      {second ? 'Try once more' : 'Say it again'}
    </button>
  )
  // Only something to learn gets the white card, so that they notice it.
  if (!fix && !advice && !second && !perhaps)
    return (
      <div className="calm" role="status">
        <p>{recalled ? 'You remembered the phrase from last time.' : NOTHING_SHOWN[answer.doubt ?? '']}</p>
        {sayAgain}
      </div>
    )

  return (
    <section className="last" aria-label="Your last answer">
      <div className="what" aria-live="polite">
        <p className="small">
          {fix?.guess ? 'I think you mean' : fix ? 'Say it like this' : 'Your last answer'} {kind && <span className="badge">{BADGES[kind]}</span>}
        </p>
        {recalled && <p className="recalled">You remembered the phrase from last time.</p>}
        {advice && (
          <div>
            <p className="fix">Make the answer stronger</p>
            <p className="small">{advice}</p>
          </div>
        )}
        {fix ? (
          <div>
            <p className="fix">
              {fix.said ? (
                <Correction said={fix.said} better={fix.better} aloud={fix.aloud} />
              ) : (
                <mark>{fix.better}</mark>
              )}
            </p>
            <p className="small">{selfFixed ? `You fixed it yourself. ${fix.why}` : fix.why}</p>
          </div>
        ) : null}
        {perhaps && !second && (
          <p className="fix">
            If you said “{perhaps.said}”, the right way is <mark>{perhaps.better}</mark>
          </p>
        )}
        {second && <p className="small">{fixed && fix ? 'You got it right this time.' : feedback}</p>}
        {explained && <Explained explained={explained} onExplain={onExplain} />}
      </div>
      {second && (
        <Takes
          key={`${second.audio} ${playBoth}`}
          first={first}
          second={second}
          compare={fixed === true}
          canPlay={canPlay}
          playBoth={playBoth}
          onPlaying={onPlaying}
          onHeardBoth={onHeardBoth}
        />
      )}
      <div className="next-steps">
        {(fix || advice) && !explained?.text && explained?.text !== null && <Explain mine={language} onExplain={onExplain} />}
        {sayAgain}
      </div>
    </section>
  )
}

type ExplainedProps = { explained: InMyLanguage; onExplain: (language: string) => void }

/** The fix or the advice, explained in their language. */
function Explained({ explained: { language, text }, onExplain }: ExplainedProps) {
  if (!text)
    return (
      <p className="small" role="status">
        {text === null ? `Explaining in ${nameOf(language)}` : 'That did not work. Please try again.'}
      </p>
    )
  return (
    <div className="explained" role="status">
      <p lang={language}>{text}</p>
      <LanguagePicker label="Explain it in another language" value={language} onChoose={onExplain}>
        Another language
      </LanguagePicker>
    </div>
  )
}

function Explain({ mine, onExplain }: { mine: string; onExplain: (language: string) => void }) {
  if (mine)
    return (
      <button onClick={() => onExplain(mine)}>
        Explain in <span lang={mine}>{ownNameOf(mine)}</span>
      </button>
    )
  return (
    <LanguagePicker label="Explain it in my language" onChoose={onExplain}>
      Explain in my language
    </LanguagePicker>
  )
}

const MEASURES: [string, (d: Delivery) => number][] = [
  ['Long pauses', (d) => d.long_pauses],
  ['Words between pauses', (d) => d.words_between_pauses],
]

// Pauses are only worth comparing when the second take was right.
type TakesProps = { first: Take; second: Take; compare: boolean } & Pick<Props, 'canPlay' | 'playBoth' | 'onPlaying' | 'onHeardBoth'>

function Takes({ first, second, compare, canPlay, playBoth, onPlaying, onHeardBoth }: TakesProps) {
  const [queue, setQueue] = useState<(string | null)[]>(() => (playBoth && first.audio && second.audio ? [first.audio, second.audio] : []))
  const audio = useRef<HTMLAudioElement>(null)
  const waves = useWaves(first.audio, second.audio)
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
    <div className="takes">
      <div>
        {[first, second].map(
          (take, i) =>
            take.audio && (
              <button
                key={i}
                className="play"
                disabled={!canPlay}
                aria-label={`${current === take.audio ? 'Stop' : 'Play'} ${NAMES[i].toLowerCase()}`}
                onClick={() => setQueue(current === take.audio ? [] : [take.audio])}
              >
                <svg viewBox="0 0 10 10" aria-hidden="true">
                  <path d={current === take.audio ? 'M1 1h8v8H1z' : 'M1.5 0v10L10 5z'} />
                </svg>
                {NAMES[i]}
                <Wave bars={waves[i]} />
              </button>
            ),
        )}
      </div>
      {compare &&
        first.delivery &&
        second.delivery &&
        // With no long pauses in either take, words between them is only a count of words.
        MEASURES.slice(0, first.delivery.long_pauses + second.delivery.long_pauses ? 2 : 1).map(([name, of]) => (
          <p key={name} className="small">
            {name}: {of(first.delivery!)} before, <b>{of(second.delivery!)} after</b>
          </p>
        ))}
      <audio ref={audio} onEnded={() => setQueue((now) => now.slice(1))} />
    </div>
  )
}
