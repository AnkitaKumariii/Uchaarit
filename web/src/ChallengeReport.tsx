import { useRef, useState } from 'react'
import { type Part, PARTS } from './topics'
import type { Report, Speech } from './reports'
import { useWaves } from './useWaves'
import { Wave } from './Wave'

type Challenge = NonNullable<Report['challenge']>

/** Both takes side by side, with their sound right after a challenge. */
export function ChallengeTakes({ challenge: { first, second }, audio = [] }: { challenge: Challenge; audio?: (string | null)[] }) {
  const player = useRef<HTMLAudioElement>(null)
  const [playing, setPlaying] = useState<number | null>(null)
  const waves = useWaves(audio[0], audio[1])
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
  const rows: [string, (speech: Speech) => number][] = [
    ['Long pauses', (speech) => speech.long_pauses],
    ['Um and uh', (speech) => speech.fillers],
    ['Words', (speech) => speech.words],
  ]

  return (
    <div className="talks">
      {takes.map(({ parts }, i) => (
        <section key={i} aria-label={`Take ${i + 1}`}>
          {audio[i] ? (
            <button className="play" aria-label={`${playing === i ? 'Stop' : 'Play'} take ${i + 1}`} onClick={() => play(i)}>
              <svg viewBox="0 0 10 10" aria-hidden="true">
                <path d={playing === i ? 'M1 1h8v8H1z' : 'M1.5 0v10L10 5z'} />
              </svg>
              Take {i + 1}
              <Wave bars={waves[i]} />
            </button>
          ) : (
            second && <p>Take {i + 1}</p>
          )}
          {parts && <Parts had={parts} />}
        </section>
      ))}
      {takes.every(({ speech }) => speech) && (
        <table>
          <thead>
            <tr>
              <td />
              {takes.map((_, i) => (
                <th key={i} scope="col">
                  Take {i + 1}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map(([name, of]) => (
              <tr key={name}>
                <th scope="row">{name}</th>
                {takes.map(({ speech }, i) => (
                  <td key={i}>{of(speech!)}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <audio ref={player} onEnded={() => setPlaying(null)} />
    </div>
  )
}

/** Which of the four parts a talk had. */
export function Parts({ had }: { had: Part[] }) {
  return (
    <ul className="parts">
      {PARTS.map(({ part, short }) => (
        <li key={part} className="badge" data-there={had.includes(part)}>
          <span aria-hidden="true">{had.includes(part) ? '✓' : '○'}</span> {short}
          {!had.includes(part) && <span className="unseen">, not yet</span>}
        </li>
      ))}
    </ul>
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
