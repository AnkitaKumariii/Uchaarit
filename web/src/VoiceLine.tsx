import { useEffect, useRef } from 'react'
import type { Level } from './audio'

const WIDTH = 480
const MIDDLE = 48
const POINTS = 49

/** A line that moves with whoever is talking and rests flat while it waits. */
export function VoiceLine({ level }: { level: Level }) {
  const path = useRef<SVGPathElement>(null)

  useEffect(() => {
    const slow = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    let loudness = 0
    let frame = 0

    const draw = (time: number) => {
      loudness += (level() - loudness) * 0.2
      const points = Array.from({ length: POINTS }, (_, i) => {
        const across = i / (POINTS - 1)
        const taper = Math.sin(Math.PI * across) ** 2
        const phase = slow ? 0 : time / 160
        const wave = Math.sin(across * 26 - phase) * 0.7 + Math.sin(across * 41 + phase * 0.6) * 0.3
        return `${(across * WIDTH).toFixed(1)} ${(MIDDLE + wave * taper * loudness * 44).toFixed(1)}`
      })
      path.current?.setAttribute('d', `M${points.join('L')}`)
      frame = requestAnimationFrame(draw)
    }
    frame = requestAnimationFrame(draw)
    return () => cancelAnimationFrame(frame)
  }, [level])

  return (
    <svg className="voice-line" viewBox={`0 0 ${WIDTH} ${MIDDLE * 2}`} aria-hidden="true">
      <path ref={path} d={`M0 ${MIDDLE}H${WIDTH}`} />
    </svg>
  )
}
