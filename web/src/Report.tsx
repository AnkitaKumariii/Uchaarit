import type { ReactNode } from 'react'
import { next } from './memory'
import { dayOf, kindOf, MEASURES, type Mistake, type Report as Made, round, spoke, usual } from './progress'

type Props = {
  report: Made
  earlier: Made[] // Before this one, newest first.
  fresh?: boolean // It is the report of the chat that just ended.
  message?: string
  children: ReactNode // What they can do next.
}

/** What one chat showed: the best moment, every mistake, one answer said better, and how they spoke. */
export function Report({ report, earlier, fresh, message, children }: Props) {
  const { best, mistakes, stronger, advice, answers, speech } = report
  const news = mistakes.filter((m) => !m.mentioned)
  const talkedAbout = mistakes.filter((m) => m.mentioned)
  const phrase = fresh ? next() : undefined

  return (
    <main className="start report">
      <header>
        <p className="wordmark">Uchaarit</p>
        <p className="small">
          {kindOf(report)}, {dayOf(report)}
        </p>
      </header>

      {message && <p role="status">{message}</p>}

      <div className="split">
        <div className="panel">
          <div className="moment">
            <h1>{best ? <Best best={best} /> : `You gave ${count(answers, 'answer')} in English.`}</h1>
            {speech && <Speaking report={report} earlier={earlier} />}
          </div>
        </div>

        <div className="findings">
          {news.length > 0 && <Mistakes title="We also noticed" mistakes={news} />}
          {talkedAbout.length > 0 && <Mistakes title="You worked on" mistakes={talkedAbout} />}
          {!mistakes.length && <p>We found no mistake that we were sure of.</p>}
          {advice.length > 0 && (
            <section>
              <h2>For stronger answers</h2>
              <ul>
                {advice.map(({ question, advice }, i) => (
                  <li key={i}>
                    <p className="small">{question}</p>
                    <p>{advice}</p>
                  </li>
                ))}
              </ul>
            </section>
          )}
          {stronger && (
            <section>
              <h2>One answer, said better</h2>
              <p className="small">{stronger.question}</p>
              <p className="better">{stronger.better}</p>
              <details>
                <summary className="small">What you said</summary>
                <p>{stronger.said}</p>
              </details>
            </section>
          )}
          {phrase && (
            <section>
              <h2>Coming back</h2>
              <p>
                A new question will bring back <mark>{phrase.better}</mark>
              </p>
            </section>
          )}
          <div className="actions">{children}</div>
        </div>
      </div>
    </main>
  )
}

function Best({ best }: { best: NonNullable<Made['best']> }) {
  const change = (
    <>
      <s>{best.said}</s> <mark>{best.better}</mark>
    </>
  )
  switch (best.kind) {
    case 'self_fixed':
      return <>You put it right yourself: {change}</>
    case 'used_fix':
      return <>Your second take was better: {change}</>
    case 'recalled':
      return (
        <>
          You remembered <mark>{best.better}</mark> from an earlier chat.
        </>
      )
    case 'fewer_pauses':
      return (
        <>
          Your long pauses went from {best.first} to <mark>{best.second || 'none'}</mark> in one more take.
        </>
      )
  }
}

function Speaking({ report, earlier }: { report: Made; earlier: Made[] }) {
  if (!report.speech) return null
  if (!spoke(report))
    return <p className="small">Talk for a little longer next time, and you will also see how your speaking changes.</p>
  const { speech } = report
  const before = earlier.filter(spoke).length
  return (
    <table>
      <thead>
        <tr>
          <td />
          <th scope="col">This chat</th>
          {before > 0 && <th scope="col">{before === 1 ? 'The one before' : 'Your usual'}</th>}
        </tr>
      </thead>
      <tbody>
        {MEASURES.map((measure) => (
          <tr key={measure.name}>
            <th scope="row">{measure.name}</th>
            <td>{round(measure.of(speech))}</td>
            {before > 0 && <td>{round(usual(earlier, measure)!)}</td>}
          </tr>
        ))}
      </tbody>
    </table>
  )
}

function Mistakes({ title, mistakes }: { title: string; mistakes: Mistake[] }) {
  return (
    <section>
      <h2>{title}</h2>
      <ul>
        {mistakes.map(({ said, better, why, fixed }) => (
          <li key={`${said} ${better}`}>
            <p>
              <s>{said}</s> <mark>{better}</mark>
            </p>
            {(why || fixed) && (
              <p className="small">
                {why} {fixed && 'You then said it the better way.'}
              </p>
            )}
          </li>
        ))}
      </ul>
    </section>
  )
}

const count = (number: number, name: string) => (number === 1 ? `1 ${name}` : `${number} ${name}s`)
