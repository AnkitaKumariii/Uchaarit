import { useCallback, useEffect, useRef } from 'react'
import type { Level } from './audio'
import type { Character, Mood } from './character'
import { feelingIn, PAUSE } from './feelings'
import { useCharacter } from './useCharacter'
import type { View } from './useConversation'
import { latestNews, useNews } from './useNews'

/** The mascot as the coach, in the middle of the voices. Its mouth moves with the coach's voice. */
export function CoachFace({ view, level }: { view: View; level: Level }) {
  const now = useRef({ view, level })
  const news = useNews(view)

  useEffect(() => {
    now.current = { view, level }
  }, [view, level])

  const talk = useCallback((_: HTMLElement, character: Character) => {
    const beside = window.matchMedia('(min-width: 64rem)') // Where the corrections are. See .slot in index.css.
    let heardAt = -Infinity
    const frame = (time: number) => {
      const { view, level } = now.current
      const loud = level()
      const theirs = view.turn === 'listening'
      if (theirs && loud > 0) heardAt = time
      character.say(view.turn === 'speaking' && !view.name ? loud : 0)

      const latest = latestNews(news, theirs && !!view.you)
      const mood = latest?.is ?? feelingIn(view, time - heardAt < PAUSE)
      if (mood === 'laughing' && latest?.isNew) {
        latest.isNew = false
        character.hop()
      }
      character.feel(mood === 'pointing' && !beside.matches ? 'pointingDown' : mood)
      if (mood === 'pointing') character.look(beside.matches ? 0.75 : 0.2, beside.matches ? 0.1 : -0.8)
      else if (mood === 'thinking') character.look(0.4, 0.8)
      else character.look(0, theirs ? -0.1 : 0)
    }
    return { frame }
  }, [news])
  const [place, alive] = useCharacter(talk)

  return (
    <div className="mascot" ref={place} data-alive={alive} aria-hidden="true">
      <img src="/mascot.webp" alt="" width="640" height="640" />
    </div>
  )
}

/** The mascot with the learner outside a chat, such as in a 45-second talk: it shows one thing until it gets another. */
export function Company({ mood, level }: { mood: Mood; level: Level }) {
  const now = useRef({ mood, level })
  useEffect(() => {
    now.current = { mood, level }
  }, [mood, level])

  const show = useCallback((_: HTMLElement, character: Character) => {
    const frame = () => {
      const { mood, level } = now.current
      character.feel(mood)
      character.say(mood === 'speaking' ? level() : 0)
      character.look(mood === 'thinking' ? 0.4 : 0, mood === 'thinking' ? 0.8 : 0)
    }
    return { frame }
  }, [])
  const [place, alive] = useCharacter(show)

  return (
    <div className="mascot" ref={place} data-alive={alive} aria-hidden="true">
      <img src="/mascot.webp" alt="" width="640" height="640" />
    </div>
  )
}
