import type { ReactNode } from 'react'
import { ChallengeTakes, KeyPoints } from './ChallengeReport'
import { Correction } from './Correction'
import { next } from './memory'
import { BADGES, dayOf, kindOf, MEASURES, type Mistake, type Report as Made, round, spoke, usual } from './reports'
import { Shown } from './Shown'
import { PARTS } from './situations'
import { partsOf } from './topics'
import { Wordmark } from './Wordmark'

type Props = {
  report: Made
  earlier: Made[] // Before this one, newest first.
  fresh?: boolean // It is the report of the chat that just ended.
  message?: string
  audio?: (string | null)[] // The takes of a challenge that just ended.
  children: ReactNode // What they can do next.
}

/** What one chat showed: the best moment, every mistake, one answer said better, and how they spoke. */
export function Report({ report, earlier, fresh, message, audio, children }: Props) {
  const { best, mistakes, natural = [], stronger, advice, answers, speech, challenge, situation, sections = [] } = report
  const news = mistakes.filter((m) => !m.mentioned)
  const talkedAbout = mistakes.filter((m) => m.mentioned)
  const phrase = fresh ? next() : undefined

  return (
    <main className="start report">
      <header>
        <Wordmark />
        <p className="small">
          {challenge ? challenge.area : kindOf(report)}, {dayOf(report)}
        </p>
      </header>

      {message && <p role="status">{message}</p>}

      <div className="split">
        <div className="panel">
          <div className="moment">
            {(challenge || situation?.about) && <p>{challenge?.topic ?? situation?.about}</p>}
            <h1>
              {best ? (
                <Best best={best} />
              ) : challenge ? (
                partsOf(challenge.second ?? challenge.first)
              ) : (
                `You gave ${count(answers, 'answer')} in English.`
              )}
            </h1>
            {challenge ? (
              <ChallengeTakes challenge={challenge} audio={audio} />
            ) : (
              speech && <Speaking report={report} earlier={earlier.filter((r) => !r.challenge)} />
            )}
          </div>
        </div>

        <div className="findings">
          {sections.length > 0 && <Shown sections={sections} />}
          {situation && situation.parts.length > 0 && <Covered parts={situation.parts} />}
          {challenge?.best_sentence && (
            <section>
              <h2>Your best sentence</h2>
              <p className="better">{challenge.best_sentence}</p>
            </section>
          )}
          {challenge && <KeyPoints challenge={challenge} />}
          {news.length > 0 && <Mistakes title={challenge || situation ? 'Things to improve' : 'We also noticed'} mistakes={news} />}
          {talkedAbout.length > 0 && <Mistakes title="You worked on" mistakes={talkedAbout} />}
          {!mistakes.length && <p>We didn't find any clear mistakes.</p>}
          {natural.length > 0 && (
            <section>
              <h2>More natural ways to say it</h2>
              <ul>
                {natural.map(({ said, better }) => (
                  <li key={better}>
                    <p className="small">You said: {said}</p>
                    <p>
                      <mark>{better}</mark>
                    </p>
                  </li>
                ))}
              </ul>
            </section>
          )}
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
              <h2>{challenge ? 'A better version of your talk' : 'A better version of one answer'}</h2>
              {!challenge && <p className="small">{stronger.question}</p>}
              <p className="better">{stronger.better}</p>
              <details>
                <summary className="small">What you said</summary>
                <p>{stronger.said}</p>
              </details>
            </section>
          )}
          {phrase && (
            <section>
              <h2>To practise next time</h2>
              <p>
                <mark>{phrase.aloud}</mark>
              </p>
            </section>
          )}
          <div className="actions">{children}</div>
        </div>
      </div>
    </main>
  )
}

function Covered({ parts }: { parts: { name: string; there: boolean }[] }) {
  const named = parts.filter(({ name }) => name in PARTS)
  const lists = [
    { title: 'What we heard', found: named.filter((p) => p.there) },
    { title: 'To add next time', found: named.filter((p) => !p.there) },
  ]
  return lists.map(
    ({ title, found }) =>
      found.length > 0 && (
        <section key={title}>
          <h2>{title}</h2>
          <ul>
            {found.map(({ name }) => (
              <li key={name}>{PARTS[name]}</li>
            ))}
          </ul>
        </section>
      ),
  )
}

function Best({ best }: { best: NonNullable<Made['best']> }) {
  const change = <Correction said={best.said} better={best.better} aloud={best.aloud} />
  switch (best.kind) {
    case 'self_fixed':
      return <>You fixed it yourself: {change}</>
    case 'used_fix':
      return <>Your second take was better: {change}</>
    case 'chose_fix':
      return <>You picked the right one: {change}</>
    case 'recalled':
      return (
        <>
          You remembered <mark>{best.better.replace(/\.$/, '')}</mark> from an earlier chat.
        </>
      )
    case 'fewer_pauses':
      return (
        <>
          Your long pauses went from {best.first} to <mark>{best.second || 'none'}</mark> in your second take.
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
        {mistakes.map(({ said, better, aloud, why, fixed, topic }) => (
          <li key={`${said} ${better}`}>
            <p className="kind">
              <span className="badge">{BADGES[topic]}</span>
              {fixed && <span className="fixed">✓ Fixed</span>}
            </p>
            <p>
              <Correction said={said} better={better} aloud={aloud} />
            </p>
            {why && <p className="small">{why}</p>}
          </li>
        ))}
      </ul>
    </section>
  )
}

const count = (number: number, name: string) => (number === 1 ? `1 ${name}` : `${number} ${name}s`)
