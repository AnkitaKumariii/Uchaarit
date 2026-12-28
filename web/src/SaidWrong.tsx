import { useEffect, useRef, useState } from 'react'
import { Speaker } from './audio'
import { ownSet, voiceOf } from './sounds'
import type { Sounds } from './useConversation'

const MOST = 2 // Words at a time. The report has them all.

type Props = {
  sounds: Sounds
  canPlay: boolean
  onPlaying: (playing: boolean) => void // Then the coach must not hear it.
}

/** The words of the last answer in which one sound was swapped for another. */
export function SaidWrong({ sounds: { wrong, problem }, canPlay, onPlaying }: Props) {
  const [playing, setPlaying] = useState('')
  const [failed, setFailed] = useState('')
  const speaker = useRef<Speaker>(null)

  useEffect(
    () => () => {
      if (!speaker.current) return
      speaker.current.close()
      speaker.current = null
      onPlaying(false)
    },
    [onPlaying],
  )

  async function hear(word: string) {
    const now = (speaker.current ??= new Speaker()) // After a tap, or the browser keeps it silent.
    const over = () => {
      if (speaker.current !== now) return
      setPlaying('')
      onPlaying(false)
    }
    setPlaying(word)
    setFailed('')
    onPlaying(true)
    try {
      const { id } = await ownSet([word])
      const sound = await voiceOf(id, 0, 0)
      if (speaker.current !== now) return
      now.play(sound)
      now.whenFinished(over)
    } catch (error) {
      over()
      setFailed((error as Error).message)
    }
  }

  if (!wrong.length)
    return (
      <p className="calm" role="status">
        {NOTHING[problem]}
      </p>
    )

  return (
    <section className="last sounds" aria-label="Your pronunciation">
      <div className="what">
        <p className="small">Your pronunciation</p>
        {wrong.slice(0, MOST).map(({ word, wanted, heard, tip }) => (
          <div key={word} className="off">
            <p className="fix">
              In <mark>{word}</mark>, we heard {heard} instead of {wanted}.
            </p>
            <button onClick={() => void hear(word)} disabled={!canPlay || playing !== ''}>
              Hear "{word}"
            </button>
            <p className="small">{tip}</p>
          </div>
        ))}
        {failed && <p className="notice">{failed}</p>}
      </div>
    </section>
  )
}

const NOTHING = {
  '': 'We heard no mixed-up sounds in that answer.',
  unchecked: 'The pronunciation of that answer could not be checked.',
  used_up: "That's all the pronunciation checking for today. You can still talk as usual.",
}
