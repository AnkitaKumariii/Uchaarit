import { useEffect, useRef } from 'react'
import type { Level } from './audio'
import { settling } from './loudness'

export type Speaker = 'coach' | 'you'

const CELL = 12 // Pixels between marks.
const ROWS = 11
const STEP = 45 // Milliseconds for a sound to move one column outwards.
const RESTING = 'rgb(255 255 255 / 0.13)'
const MIDDLE = 'rgb(255 255 255 / 0.4)'
const GREEN = [32, 215, 97]
const CYAN = [138, 233, 255]
const PERIWINKLE = [160, 168, 255]

/** Whose voice it is, by colour: the coach's goes from cyan to periwinkle, yours is green. */
function colour(speaker: Speaker, row: number): string {
  const down = row / (ROWS - 1)
  const mix = speaker === 'you' ? GREEN : CYAN.map((start, i) => Math.round(start + (PERIWINKLE[i] - start) * down))
  return `rgb(${mix.join(' ')})`
}

/** A grid of small marks. The voice starts in the middle and travels outwards, so its shape is what was just said.
 *  When the voice stops, the whole grid goes flat. */
export function VoiceGrid({ level, speaker }: { level: Level; speaker: Speaker }) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const now = useRef({ level, speaker })
  useEffect(() => {
    now.current = { level, speaker }
  }, [level, speaker])

  useEffect(() => {
    const element = canvas.current
    const pen = element?.getContext('2d')
    if (!element || !pen) return

    const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    let sounds: { loudness: number; speaker: Speaker }[] = [] // The newest is first.
    let columns = 0
    let loudness = 0
    let last = 0
    let voice = { at: -Infinity, speaker: now.current.speaker }
    let frame = 0

    const fit = () => {
      const sharp = window.devicePixelRatio || 1
      columns = Math.floor(element.clientWidth / CELL)
      if (columns % 2 === 0) columns -= 1 // So that there is a middle one.
      element.width = element.clientWidth * sharp
      element.height = ROWS * CELL * sharp
      pen.setTransform(sharp, 0, 0, sharp, (element.width - columns * CELL * sharp) / 2, 0)
    }

    const draw = (time: number) => {
      frame = requestAnimationFrame(draw)
      const { level, speaker } = now.current
      if (speaker !== voice.speaker) loudness = 0 // The end of one voice must not take the colour of the other.
      const height = level()
      voice = { at: height > 0 ? time : voice.at, speaker }
      loudness += (height - loudness) * 0.35
      if (time - last < STEP) return
      last = time
      const half = (columns - 1) / 2
      const shown = settling(time - voice.at)
      sounds = shown > 0 ? [{ loudness, speaker }, ...sounds].slice(0, half + 1) : []

      pen.clearRect(-CELL, 0, (columns + 2) * CELL, ROWS * CELL)
      for (let column = 0; column < columns; column++) {
        const away = Math.abs(column - half)
        const sound = sounds[still ? 0 : away]
        const fade = Math.cos((away / (half + 1)) * (Math.PI / 2))
        const reach = sound ? sound.loudness * shown * fade * (ROWS / 2) : 0
        for (let row = 0; row < ROWS; row++) {
          const up = Math.abs(row - (ROWS - 1) / 2)
          const lit = sound && reach > 0.35 && up < reach
          pen.fillStyle = lit ? colour(sound.speaker, row) : up === 0 ? MIDDLE : RESTING
          const x = column * CELL + CELL / 2
          const y = row * CELL + CELL / 2
          const arm = lit ? 3.5 : 2
          pen.fillRect(x - arm, y - 0.5, arm * 2, 1)
          pen.fillRect(x - 0.5, y - arm, 1, arm * 2)
        }
      }
    }

    fit()
    const resized = new ResizeObserver(fit)
    resized.observe(element)
    frame = requestAnimationFrame(draw)
    return () => {
      resized.disconnect()
      cancelAnimationFrame(frame)
    }
  }, [])

  return <canvas className="voice" ref={canvas} style={{ height: ROWS * CELL }} aria-hidden="true" />
}
