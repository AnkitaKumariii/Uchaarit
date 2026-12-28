import { useCallback, useEffect, useRef } from 'react'
import type { Level } from './audio'
import type { Character } from './character'
import { feelingIn, type Reaction, reactionTo } from './feelings'
import { useCharacter } from './useCharacter'
import type { View } from './useConversation'

const REACTS = 2600 // Milliseconds.
const PAUSE = 700 // Milliseconds. Shorter silences are part of talking.

/** The mascot as the coach, in the middle of the voices. Its mouth moves with the coach's voice. */
export function CoachFace({ view, level }: { view: View; level: Level }) {
  const now = useRef({ view, level })
  const reaction = useRef<{ is: Reaction; isNew: boolean; until: number } | null>(null)
  const shown = useRef(new Set<string>())
  const answer = view.answers.at(-1)
  const is = answer && view.nudge !== answer.number && view.turn !== 'reporting' ? reactionTo(answer) : null
  const news = is && `${answer!.number} ${is}`

  useEffect(() => {
    now.current = { view, level }
  }, [view, level])

  useEffect(() => {
    if (!news || shown.current.has(news)) return // After an interruption an older answer is the last one again.
    shown.current.add(news)
    reaction.current = { is: news.split(' ')[1] as Reaction, isNew: true, until: performance.now() + REACTS }
  }, [news])

  const talk = useCallback((_: HTMLElement, character: Character) => {
    const beside = window.matchMedia('(min-width: 64rem)') // Where the corrections are. See .slot in index.css.
    let heardAt = -Infinity
    const frame = (time: number) => {
      const { view, level } = now.current
      const loud = level()
      const theirs = view.turn === 'listening'
      if (theirs && loud > 0) heardAt = time
      character.say(view.turn === 'speaking' && !view.name ? loud : 0)

      const talking = theirs && !!view.you
      if (reaction.current && (talking || performance.now() > reaction.current.until)) reaction.current = null // Nothing distracts them while they talk.
      const mood = reaction.current?.is ?? feelingIn(view, time - heardAt < PAUSE)
      if (mood === 'laughing' && reaction.current?.isNew) {
        reaction.current.isNew = false
        character.hop()
      }
      character.feel(mood === 'pointing' && !beside.matches ? 'pointingDown' : mood)
      if (mood === 'pointing') character.look(beside.matches ? 0.75 : 0.2, beside.matches ? 0.1 : -0.8)
      else if (mood === 'thinking') character.look(0.4, 0.8)
      else character.look(0, theirs ? -0.1 : 0)
    }
    return { frame }
  }, [])
  const [place, alive] = useCharacter(talk)

  return (
    <div className="mascot" ref={place} data-alive={alive} aria-hidden="true">
      <img src="/mascot.webp" alt="" width="640" height="640" />
    </div>
  )
}
