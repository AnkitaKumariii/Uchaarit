import { useRef, useState } from 'react'
import { PARTS } from './topics'
import type { ChallengeTake, Report } from './reports'

type Challenge = NonNullable<Report['challenge']>

/** Both takes side by side, with their sound right after a challenge. */
export function ChallengeTakes({ challenge: { first, second }, audio = [] }: { challenge: Challenge; audio?: (string | null)[] }) {
  const player = useRef<HTMLAudioElement>(null)
  const [playing, setPlaying] = useState<number | null>(null)
  const takes = second ? [first, second] : [first]
  const play = (number: number) => {
    const element = player.current
    if (!element) return
    element.pause()
    if (playing === number) return setPlaying(null)
    element.src = audio[number]!
    element.play().then(
      () => setPlaying(number),
      () => setPlaying(null),
    )
  }
  const rows: [string, (take: ChallengeTake) => string | number][] = [
    ...(takes.every(({ parts }) => parts)
      ? PARTS.map(({ part, name }): [string, (take: ChallengeTake) => string] => [
          name,
          ({ parts }) => (parts!.includes(part) ? 'Yes' : 'Not yet'),
        ])
      : []),
    ...(takes.every(({ speech }) => speech)
      ? ([
          ['Long pauses', ({ speech }) => speech!.long_pauses],
          ['Um and uh', ({ speech }) => speech!.fillers],
          ['Words', ({ speech }) => speech!.words],
        ] as [string, (take: ChallengeTake) => number][])
      : []),
  ]

  return (
    <div>
      <table>
        <thead>
          <tr>
            <td />
            {takes.map((_, i) => (
              <th key={i} scope="col">
                {audio[i] ? (
                  <button className="play" aria-label={`${playing === i ? 'Stop' : 'Play'} take ${i + 1}`} onClick={() => play(i)}>
                    <svg viewBox="0 0 10 10" aria-hidden="true">
                      <path d={playing === i ? 'M1 1h8v8H1z' : 'M1.5 0v10L10 5z'} />
                    </svg>
                    Take {i + 1}
                  </button>
                ) : (
                  `Take ${i + 1}`
                )}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map(([name, of]) => (
            <tr key={name}>
              <th scope="row">{name}</th>
              {takes.map((take, i) => (
                <td key={i}>{of(take)}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      <audio ref={player} onEnded={() => setPlaying(null)} />
    </div>
  )
}

/** What they covered in either take, and what they could add. */
export function KeyPoints({ challenge: { points, first, second } }: { challenge: Challenge }) {
  if (!first.covered) return null
  const covered = new Set([...first.covered, ...(second?.covered ?? [])])
  const groups = [
    { title: 'What you covered', of: points.filter((_, i) => covered.has(i)) },
    { title: 'What you could add', of: points.filter((_, i) => !covered.has(i)) },
  ]
  return groups.map(
    ({ title, of }) =>
      of.length > 0 && (
        <section key={title}>
          <h2>{title}</h2>
          <ul>
            {of.map((point) => (
              <li key={point}>{point}</li>
            ))}
          </ul>
        </section>
      ),
  )
}
