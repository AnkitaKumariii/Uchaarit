import { useCallback, useEffect, useRef } from 'react'
import type { Level } from './audio'
import type { Cast, Character, Seat } from './character'
import { feelingsAt, PAUSE } from './feelings'
import { Face } from './People'
import type { View } from './useConversation'
import { useCharacter } from './useCharacter'
import { latestNews, useNews } from './useNews'

/** The learner is green, like their voice. Everyone else has the colour of their name in index.css, only stronger. */
const LOOKS: Record<string, Seat> = {
  Interviewer: { colour: '#22aee6', glasses: true },
  Neha: { colour: '#ff6f96', glasses: true },
  Rohan: { colour: '#4d7dff' },
  Dev: { colour: '#ff9d1f', glasses: true },
  Ishita: { colour: '#9a63ff' },
}

const casts = new Map<string, Cast>()

/** Two face each other across a small table. More of them sit along a round one. */
function castOf(names: readonly string[]): Cast {
  const key = names.join()
  const all = [...names, 'You']
  const middle = (all.length - 1) / 2
  const cast: Cast = casts.get(key) ?? {
    seats: all.map((name, i) =>
      all.length === 2
        ? { ...LOOKS[name], x: i ? 2.05 : -2.05, turn: i ? -0.62 : 0.62 }
        : { ...LOOKS[name], x: (i - middle) * 2.62, z: Math.abs(i - middle) * 0.35, turn: (middle - i) * 0.2 },
    ),
    table: all.length === 2 ? { wide: 0.95, deep: 0.8, z: 0.2 } : { wide: middle * 2.62 + 1.1, deep: 1.7, z: 1.5 },
    stools: all.length === 2,
  }
  casts.set(key, cast) // The same one each time, or it would be drawn from the start.
  return cast
}

/** Everyone in this chat, sitting together. The one who talks moves their mouth, and the others look at them.
 *  Before a chat there is no view, and they talk among themselves without a sound. */
export function Table({ names, view, level }: { names: readonly string[]; view?: View; level?: Level }) {
  const now = useRef({ names, view, level })
  const news = useNews(view)
  useEffect(() => {
    now.current = { names, view, level }
  }, [names, view, level])

  const play = useCallback((_: HTMLElement, ...characters: Character[]) => {
    const pair = characters.length === 2
    const last = characters.length - 1
    let heardAt = -Infinity
    const frame = (time: number) => {
      const { names, view, level } = now.current
      if (!view || !level) return chatter(characters, time)
      const loud = level()
      const theirs = view.turn === 'listening'
      if (theirs && loud > 0) heardAt = time
      const latest = latestNews(news, theirs && !!view.you)
      const seated = feelingsAt(view, names, time - heardAt < PAUSE)
      characters.forEach((character, seat) => {
        const { mood, speaks, looksAt } = seated[seat]
        character.say(speaks ? loud : 0)
        // Pointing at a correction would look like pointing at a person.
        const reacts = latest && latest.is !== 'pointing' && !speaks && (pair || seat === last) ? latest.is : null
        character.feel(reacts ?? mood)
        if (reacts === 'laughing' && latest?.isNew && seat === last) {
          latest.isNew = false
          character.hop()
        }
        lookFrom(character, seat, looksAt, characters.length, time)
      })
    }
    return { frame }
  }, [news])
  const [place, alive] = useCharacter(play, castOf(names))

  const talks = view?.turn === 'listening' ? 'You' : view?.turn === 'speaking' ? view.name || (names.length === 1 && names[0]) : ''
  const all = [...names, 'You']
  return (
    <div className="table" data-seats={all.length} data-alive={alive}>
      <div className="seats" ref={place} aria-hidden="true" />
      <ul className="names" aria-label="Who is here">
        {all.map((name) => (
          <li key={name} aria-current={name === talks}>
            <Face name={name} />
            {name}
          </li>
        ))}
      </ul>
    </div>
  )
}

/** Turns a head to another seat. Without one, to everybody, a little to each side. */
function lookFrom(character: Character, seat: number, to: number | null, seats: number, time: number) {
  if (seats === 2) character.look(seat ? -0.35 : 0.35, 0)
  else if (to === null || to === seat) character.look(Math.sin(time / 900 + seat * 2) * 0.5, 0)
  else character.look(Math.sign(to - seat) * Math.min(1.15, 0.65 + Math.abs(to - seat) * 0.2), 0)
}

const TALKS = 2600 // Milliseconds.

function chatter(characters: Character[], time: number) {
  const talking = Math.floor(time / TALKS) % characters.length
  const words = Math.max(0, Math.sin(time / 75) * 0.5 + Math.sin(time / 190) * 0.4) * (time % TALKS < TALKS - 500 ? 1 : 0)
  characters.forEach((character, seat) => {
    character.say(seat === talking ? words : 0)
    character.feel(seat === talking ? 'speaking' : 'listening')
    lookFrom(character, seat, talking, characters.length, time)
  })
}
