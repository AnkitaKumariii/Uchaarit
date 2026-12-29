import { type ReactNode, useState } from 'react'
import { ChallengeTakes, KeyPoints } from './ChallengeReport'
import { Correction } from './Correction'
import { Mascot } from './Mascot'
import { next } from './memory'
import { BADGES, dayOf, kindOf, MEASURES, type Mistake, type Report as Made, round, spoke, usual } from './reports'
import { Shown } from './ShownTopics'
import { PARTS } from './situations'
import { partsOf } from './topics'
import { Wordmark } from './Wordmark'

type Props = {
  report: Made
  earlier: Made[] // Before this one, newest first.
  fresh?: boolean // It is the report of the chat that just ended.
  message?: string
  audio?: (string | null)[] // The takes of a challenge that just ended.
  onPractise?: (words: string[]) => Promise<void> // Their unclear words. Not there if this website can't check them.
  children: ReactNode // What they can do next.
}

/** What one chat showed: the best moment, every mistake, one answer said better, and how they spoke. */
export function Report({ report, earlier, fresh, message, audio, onPractise, children }: Props) {
  const { best, mistakes, natural = [], unchecked = 0, stronger, advice, answers, speech, challenge, situation, unclear, sections = [] } = report
  const news = mistakes.filter((m) => !m.mentioned)
  const talkedAbout = mistakes.filter((m) => m.mentioned)
  const phrase = fresh ? next() : undefined

  return (
    <main className="start report" data-fresh={fresh}>
      <header>
        {fresh ? <Wordmark /> : <p className="title">Progress</p>}
        <p className="small">
          {challenge ? challenge.area : kindOf(report)}, {dayOf(report)}
        </p>
      </header>

      {message && <p role="status">{message}</p>}

      <div className="split">
        <div className="panel">
          <div className="moment">
            <Mascot />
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
          {!mistakes.length && unchecked < answers && <p>We didn't find any clear mistakes.</p>}
          {unchecked > 0 && <p>{notChecked(unchecked, answers)}</p>}
          {unclear && <Unclear unclear={unclear} onPractise={onPractise} />}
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

/** So that nobody takes "no mistakes" to mean that all of it was right. */
function notChecked(unchecked: number, answers: number): string {
  const which = answers === 1 ? 'your answer' : unchecked === answers ? 'your answers' : `${unchecked} of your ${answers} answers`
  return `We could not fully check ${which}, so there may be mistakes that we missed.`
}

type UnclearProps = { unclear: NonNullable<Made['unclear']>; onPractise?: (words: string[]) => Promise<void> }

function Unclear({ unclear, onPractise }: UnclearProps) {
  const [problem, setProblem] = useState('')
  return (
    <section>
      <h2>Your pronunciation</h2>
      {unclear.length === 0 && <p>We heard no mixed-up sounds in the answers we checked.</p>}
      <ul>
        {unclear.map(({ word, wanted, heard, clear_later }) => (
          <li key={word}>
            <p>
              In <mark>{word}</mark>, we heard {heard} instead of {wanted}.{' '}
              {clear_later && <span className="fixed">✓ Clear later on</span>}
            </p>
          </li>
        ))}
      </ul>
      {unclear.length > 0 && onPractise && (
        <button onClick={() => onPractise(unclear.map(({ word }) => word)).catch((error: Error) => setProblem(error.message))}>
          Practise these words
        </button>
      )}
      {problem && <p className="notice">{problem}</p>}
    </section>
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
