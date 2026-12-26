import { useEffect, useRef, useState } from 'react'
import type { Mood } from './character'

const REACH = 420 // Pixels away from the face at which the eyes have turned most of the way.
const LETS_GO = 2500 // Milliseconds after a touch, or a still mouse, until it looks around by itself.
const TIRED = 40_000 // Milliseconds of nothing until it falls asleep.
const TICKLED = 900 // Pixels of stroking, in about two seconds, that make it laugh twice.
const TOO_SLOW = 100 // Milliseconds for a frame. A device this slow keeps the picture.
const TESTED = 30 // Frames until we know that.

/** Uchaarit's mascot. It watches the mouse or the finger, and shows what it feels about the button under it.
 *  A button can choose that with data-feel. It is a still picture until its 3D code is here, and it stays one for
 *  people who asked for less motion or less data, and on devices that cannot draw it well. */
export function Mascot() {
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
        const stop = bringToLife(box, createCharacter(), () => {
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
  }, [])

  return (
    <div className="mascot" ref={place} data-alive={alive} aria-hidden="true">
      <img src="/mascot.webp" alt="" width="640" height="640" />
    </div>
  )
}

type Character = ReturnType<typeof import('./character').createCharacter>

function bringToLife(box: HTMLElement, character: Character, onTooSlow: () => void) {
  const ending = new AbortController()
  const { signal } = ending
  const now = () => performance.now()
  let frame = 0
  let last = 0
  let drawn = 0
  let testedFrom = 0
  let movedAt = now()
  let watching = false // A mouse or a finger, and not just looking around.
  let glanceAt = 0
  let pointed: Mood | null = null // What it feels about the button under the pointer.
  let laughUntil = 0
  let stroked = 0
  let from = { x: 0, y: 0, at: 0 }

  const lookAt = (x: number, y: number) => {
    const { left, top, width, height } = box.getBoundingClientRect()
    const across = x - (left + width / 2)
    const up = top + height * 0.48 - y
    const far = Math.hypot(across, up)
    const much = far && Math.tanh(far / REACH) / far
    character.look(across * much, up * much)
  }

  const laugh = () => {
    laughUntil = now() + 1400
    character.hop()
  }

  const onPoint = (event: PointerEvent) => {
    const at = now()
    const target = event.target instanceof Element ? event.target : null
    if (event.type === 'pointermove' && target && box.contains(target)) {
      stroked = Math.max(0, stroked - (at - from.at) * (TICKLED / 2000))
      if (at - from.at < 200) stroked += Math.hypot(event.clientX - from.x, event.clientY - from.y)
      if (stroked > TICKLED / 2 && at > laughUntil) {
        stroked = 0
        laugh()
      }
    }
    from = { x: event.clientX, y: event.clientY, at }
    movedAt = at
    watching = true
    feelAbout(target)
    lookAt(event.clientX, event.clientY)
  }

  const feelAbout = (target: Element | null) => {
    const thing = target?.closest<HTMLElement>('button, a, select, label')
    pointed = thing ? ((thing.dataset.feel as Mood | undefined) ?? 'curious') : target && box.contains(target) ? 'happy' : null
  }

  // The keyboard moves the focus the way a mouse moves the pointer.
  const onFocus = ({ target }: FocusEvent) => {
    if (!(target instanceof Element) || !target.matches(':focus-visible')) return
    const { left, top, width, height } = target.getBoundingClientRect()
    movedAt = now()
    watching = true
    feelAbout(target)
    lookAt(left + width / 2, top + height / 2)
  }

  const draw = (time: number) => {
    frame = requestAnimationFrame(draw)
    const passed = last ? time - last : 16
    last = time
    const still = now() - movedAt
    if (watching && still > LETS_GO) {
      watching = false
      glanceAt = 0
    }
    if (!watching && time > glanceAt) {
      glanceAt = time + 1500 + Math.random() * 2500
      const ahead = Math.random() < 0.4
      character.look(ahead ? 0 : Math.random() * 1.4 - 0.7, ahead ? 0 : Math.random() * 0.8 - 0.3)
    }
    if (still > TIRED) character.look(0, -0.5)
    character.feel(now() < laughUntil ? 'laughing' : still > TIRED ? 'sleepy' : (pointed ?? 'calm'))
    character.step(Math.min(passed, 60))

    drawn += 1
    if (drawn === 5) testedFrom = time // The first ones are slow everywhere.
    if (drawn === 5 + TESTED && (time - testedFrom) / TESTED > TOO_SLOW) onTooSlow()
  }

  const start = () => {
    if (frame) return
    last = 0
    if (drawn < 5 + TESTED) drawn = 0
    frame = requestAnimationFrame(draw)
  }
  const pause = () => {
    cancelAnimationFrame(frame)
    frame = 0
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

  document.addEventListener('pointermove', onPoint, { signal, passive: true })
  document.addEventListener('pointerdown', onPoint, { signal, passive: true })
  document.addEventListener('focusin', onFocus, { signal })
  document.documentElement.addEventListener('pointerleave', () => (pointed = null), { signal })
  // A finger that has left points at nothing.
  const lifted = (event: PointerEvent) => event.pointerType !== 'mouse' && (pointed = null)
  document.addEventListener('pointerup', lifted, { signal })
  document.addEventListener('pointercancel', lifted, { signal })
  box.addEventListener('click', laugh, { signal })
  document.addEventListener('visibilitychange', () => (last = 0), { signal })
  character.element.addEventListener('webglcontextlost', onTooSlow, { signal })

  return () => {
    ending.abort()
    pause()
    resized.disconnect()
    seen.disconnect()
    character.remove()
  }
}
