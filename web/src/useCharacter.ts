import { type RefObject, useEffect, useRef, useState } from 'react'
import type { Character } from './character'

const TOO_SLOW = 100 // Milliseconds for a frame. A device this slow keeps the picture.
const TESTED = 30 // Frames until we know that.
const LONGEST = 60 // Milliseconds. After a stop it goes on from where it was, and does not jump.

/** What someone makes the character do: before each picture of it, and nothing more once it has ended. */
export type Play = { frame: (time: number) => void; end?: () => void }

/** Draws the mascot in this box while it is in view. Until its 3D code is here the box shows its own still picture, and
 *  for good for people who asked for less motion or less data, and on devices that cannot draw it well. */
export function useCharacter(play: (box: HTMLElement, character: Character) => Play): [RefObject<HTMLDivElement | null>, boolean] {
  const place = useRef<HTMLDivElement>(null)
  const [alive, setAlive] = useState(false)

  useEffect(() => {
    const box = place.current
    const connection = (navigator as { connection?: { saveData?: boolean } }).connection
    if (!box || connection?.saveData || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
    let gone = false
    let leave = () => {}
    import('./character')
      .then(({ createCharacter }) => {
        if (gone) return
        const character = createCharacter()
        const stop = draw(box, character, play(box, character), () => {
          setAlive(false)
          leave()
        })
        leave = () => {
          leave = () => {}
          stop()
        }
        setAlive(true)
      })
      .catch(() => {}) // No 3D here, or no network. The picture stays.
    return () => {
      gone = true
      leave()
    }
  }, [play])

  return [place, alive]
}

function draw(box: HTMLElement, character: Character, { frame, end }: Play, onTooSlow: () => void) {
  let request = 0
  let last = 0
  let drawn = 0
  let testedFrom = 0

  const next = (time: number) => {
    request = requestAnimationFrame(next)
    const passed = last ? time - last : 16
    last = time
    frame(time)
    character.step(Math.min(passed, LONGEST))

    drawn += 1
    if (drawn === 5) testedFrom = time // The first ones are slow everywhere.
    if (drawn === 5 + TESTED && (time - testedFrom) / TESTED > TOO_SLOW) onTooSlow()
  }

  const start = () => {
    if (request) return
    last = 0
    if (drawn < 5 + TESTED) drawn = 0
    request = requestAnimationFrame(next)
  }
  const pause = () => {
    cancelAnimationFrame(request)
    request = 0
  }

  const fit = () => {
    character.resize(box.clientWidth)
    character.step(0)
  }
  fit()
  box.append(character.element)
  const resized = new ResizeObserver(fit)
  resized.observe(box)
  const seen = new IntersectionObserver(([entry]) => (entry.isIntersecting ? start() : pause()))
  seen.observe(box)
  const returned = () => (last = 0)
  document.addEventListener('visibilitychange', returned)
  character.element.addEventListener('webglcontextlost', onTooSlow)

  return () => {
    pause()
    end?.()
    resized.disconnect()
    seen.disconnect()
    document.removeEventListener('visibilitychange', returned)
    character.element.removeEventListener('webglcontextlost', onTooSlow)
    character.remove()
  }
}
