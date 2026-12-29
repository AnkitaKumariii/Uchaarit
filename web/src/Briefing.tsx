import { useState } from 'react'
import { Mascot } from './Mascot'
import { aDay, type Help, LISTENERS, SITUATIONS } from './situations'
import { Table } from './Table'
import type { Options, Situation } from './useConversation'

type Props = { situation: Situation; onStart: (options: Options) => void; onBack: () => void }

/** What is about to happen, and with whom. */
export function Briefing({ situation, onStart, onBack }: Props) {
  const { name, who, help } = SITUATIONS[situation]
  const [day] = useState(aDay)

  return (
    <section className="briefing" aria-labelledby="situation">
      {situation === 'project' ? <Mascot /> : <Table names={SITUATIONS[situation].people} />}
      <h2 id="situation">{name}</h2>
      <p>{who}</p>
      {situation === 'project' ? (
        <>
          <h3 id="listeners">Who will you explain it to?</h3>
          <nav className="goals" aria-labelledby="listeners">
            {LISTENERS.map(({ listener, name }) => (
              <button key={listener} onClick={() => onStart({ listener, help })}>
                {name}
                <span aria-hidden="true">→</span>
              </button>
            ))}
          </nav>
        </>
      ) : situation === 'standup' ? (
        <>
          <nav aria-label="Whose work will you talk about?">
            <button className="main" onClick={() => onStart({ help })}>
              Use my own work or studies
            </button>
            <button onClick={() => onStart({ help: day })}>Use a made-up day</button>
          </nav>
          <Helping help={{ ...day, title: 'The made-up day' }} />
        </>
      ) : (
        <nav aria-label="Start">
          <button className="main" onClick={() => onStart({ help })}>
            Join the discussion
          </button>
        </nav>
      )}
      <button className="quiet" onClick={onBack}>
        Back
      </button>
    </section>
  )
}

export function Helping({ help: { title, lines } }: { help: Help }) {
  return (
    <div className="helping">
      <p>{title}</p>
      <ul>
        {lines.map((line) => (
          <li key={line}>{line}</li>
        ))}
      </ul>
    </div>
  )
}
