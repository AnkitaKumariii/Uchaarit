import { useState } from 'react'
import {
  alike,
  type Count,
  dayOf,
  firstAndLatest,
  habits,
  IN_ONE_GO,
  kindOf,
  learned,
  type Report as Made,
  round,
  spoke,
  together,
  TOPICS,
} from './reports'
import { Wordmark } from './Wordmark'

const MOST_BARS = 20

type Props = { reports: Made[]; problem: string; onOpen: (report: Made) => void; onBack: () => void; onDelete: () => void }

/** How this learner's English changes, next to their own first chats. */
export function Progress({ reports, problem, onOpen, onBack, onDelete }: Props) {
  const [deleting, setDeleting] = useState(false)
  const phrases = learned(reports)
  const compared = alike(reports)
  const changes = habits(compared)
  const kind = compared[0]?.challenge ? 'talk' : 'chat'

  return (
    <main className="start report">
      <header>
        <Wordmark />
        <button className="end" onClick={onBack}>
          Back
        </button>
      </header>

      {problem && (
        <p className="notice" role="alert">
          {problem}
        </p>
      )}

      {reports.length === 0 ? (
        <h1>Your first report comes after your next chat.</h1>
      ) : (
        <div className="split">
          <div className="panel">
            <div className="moment">
              <Headline reports={compared.filter(spoke)} />
            </div>
          </div>

          <div className="findings">
            {changes.length > 0 && <Habits changes={changes} chats={firstAndLatest(compared)!.first.length} kind={kind} />}
            {phrases.length > 0 && (
              <section>
                <h2>Right on a later day</h2>
                <ul className="phrases">
                  {phrases.map((phrase) => (
                    <li key={phrase}>
                      <mark>{phrase}</mark>
                    </li>
                  ))}
                </ul>
              </section>
            )}
            <section>
              <h2>Your reports</h2>
              <ul className="past">
                {reports.map((report) => (
                  <li key={report.made}>
                    <button onClick={() => onOpen(report)}>
                      <span>{kindOf(report)}</span>
                      <span>{dayOf(report)}</span>
                    </button>
                  </li>
                ))}
              </ul>
            </section>
            {deleting ? (
              <div className="actions">
                <p>This deletes all your reports for good.</p>
                <button className="quiet warn" onClick={onDelete}>
                  Delete them
                </button>
                <button className="quiet" autoFocus onClick={() => setDeleting(false)}>
                  Keep them
                </button>
              </div>
            ) : (
              <div className="actions">
                <button className="quiet" onClick={() => setDeleting(true)}>
                  Delete my reports
                </button>
              </div>
            )}
          </div>
        </div>
      )}
    </main>
  )
}

function Headline({ reports }: { reports: (Made & { speech: NonNullable<Made['speech']> })[] }) {
  const groups = firstAndLatest(reports)
  if (!reports.length) return <h1>Talk for a little longer, and your progress shows here.</h1>
  const now = round(IN_ONE_GO.of(together(groups?.latest ?? reports)))
  const before = groups && round(IN_ONE_GO.of(together(groups.first)))
  return (
    <>
      <h1>
        You say <mark>{now} words</mark> in one go.
        {before !== undefined && (now === before ? ' The same as when you began.' : ` It was ${before} when you began.`)}
      </h1>
      <Bars reports={reports.slice(0, MOST_BARS).toReversed()} />
      <p className="small">One go ends when you pause for long, or finish your answer.</p>
    </>
  )
}

/** One bar for each chat, oldest first. The line above says what the chosen bar shows. */
function Bars({ reports }: { reports: (Made & { speech: NonNullable<Made['speech']> })[] }) {
  const [chosen, setChosen] = useState<number | null>(null)
  const values = reports.map((r) => IN_ONE_GO.of(r.speech))
  const highest = Math.max(...values)
  const shown = chosen ?? values.length - 1
  return (
    <figure className="bars">
      <figcaption>
        {round(values[shown])} words in one go, {dayOf(reports[shown])}
      </figcaption>
      <div onPointerLeave={() => setChosen(null)}>
        {reports.map((report, i) => (
          <button
            key={report.made}
            aria-label={`${dayOf(report)}: ${round(values[i])} words in one go`}
            aria-current={i === shown}
            onPointerEnter={() => setChosen(i)}
            onFocus={() => setChosen(i)}
            onBlur={() => setChosen(null)}
          >
            <span style={{ height: `${(100 * values[i]) / highest}%` }} />
          </button>
        ))}
      </div>
    </figure>
  )
}

function Habits({ changes, chats, kind }: { changes: ReturnType<typeof habits>; chats: number; kind: string }) {
  const say = ({ mistakes, answers }: Count) => `${mistakes || 'None'} in ${answers} ${answers === 1 ? 'answer' : 'answers'}`
  return (
    <section>
      <h2>Mistakes, then and now</h2>
      <table>
        <thead>
          <tr>
            <td />
            <th scope="col">{chats === 1 ? `First ${kind}` : `First ${chats} ${kind}s`}</th>
            <th scope="col">{chats === 1 ? `Latest ${kind}` : `Latest ${chats}`}</th>
          </tr>
        </thead>
        <tbody>
          {changes.map(({ topic, first, latest }) => (
            <tr key={topic}>
              <th scope="row">{TOPICS[topic]}</th>
              <td>{say(first)}</td>
              <td>{say(latest)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  )
}
