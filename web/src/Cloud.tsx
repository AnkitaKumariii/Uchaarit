import { useEffect, useRef, useState } from 'react'

const CORNER = 56 // Pixels.
const PUFFS = [74, 96, 62, 88, 80] // Their widths, in turns, so that the edge looks like a cloud and not like a stamp.
const ROUND = 0.62 // The radius of a puff, as a part of its width. At 0.5 it is half a circle.
const DEEP = 16 // How far inside the box the puffs start, so that they stay within it.

/** The black shape behind a thought. It fills the box around it, whatever its size. */
export function Cloud() {
  const drawing = useRef<SVGSVGElement>(null)
  const [path, setPath] = useState('')

  useEffect(() => {
    const box = drawing.current?.parentElement
    if (!box) return
    const resized = new ResizeObserver(() => setPath(cloud(box.offsetWidth, box.offsetHeight)))
    resized.observe(box)
    return () => resized.disconnect()
  }, [])

  return (
    <svg className="cloud" ref={drawing} aria-hidden="true">
      <path d={path} />
    </svg>
  )
}

function cloud(width: number, height: number): string {
  const edge = roundedBox(width - 2 * DEEP, height - 2 * DEEP)
  const widths: number[] = []
  let total = 0
  while (total < edge.length - PUFFS[0] / 2) {
    widths.push(PUFFS[widths.length % PUFFS.length])
    total += widths.at(-1)!
  }
  const fit = edge.length / total
  let along = 0
  let from = edge.at(0)
  const puffs = widths.map((puff) => {
    along += puff * fit
    const to = edge.at(along % edge.length)
    const radius = Math.hypot(to[0] - from[0], to[1] - from[1]) * ROUND
    from = to
    return `A${radius} ${radius} 0 0 1 ${to[0] + DEEP} ${to[1] + DEEP}`
  })
  const [x, y] = edge.at(0)
  return `M${x + DEEP} ${y + DEEP}${puffs.join('')}Z`
}

/** Walks clockwise around a box with round corners, from the start of its top edge. */
function roundedBox(width: number, height: number) {
  const [across, down] = [width - 2 * CORNER, height - 2 * CORNER]
  const bend = (CORNER * Math.PI) / 2
  const at = (along: number): [number, number] => {
    // Each side is a straight part and the corner after it: its start, its direction and its length.
    const sides: [number, number, number, number, number][] = [
      [CORNER, 0, 1, 0, across],
      [width, CORNER, 0, 1, down],
      [width - CORNER, height, -1, 0, across],
      [0, height - CORNER, 0, -1, down],
    ]
    for (const [x, y, right, below, long] of sides) {
      if (along <= long) return [x + right * along, y + below * along]
      along -= long
      if (along <= bend) {
        const [turned, ahead] = [CORNER * (1 - Math.cos(along / CORNER)), CORNER * Math.sin(along / CORNER)]
        return [x + right * (long + ahead) - below * turned, y + below * (long + ahead) + right * turned]
      }
      along -= bend
    }
    return [CORNER, 0]
  }
  return { length: 2 * (across + down) + 4 * bend, at }
}
