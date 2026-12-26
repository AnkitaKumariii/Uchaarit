import { useState } from 'react'
import { Parts } from './ChallengeReport'
import { Correction } from './Correction'
import { streak, week } from './memory'
import { Week } from './NextTime'
import {
  BADGES,
  type Count,
  dayOf,
  firstAndLatest,
  habits,
  IN_ONE_GO,
  learned,
  mainTrack,
  on,
  type Report as Made,
  round,
  spoke,
  titleOf,
  together,
  TOPICS,
  type Track,
} from './reports'
import { Wordmark } from './Wordmark'

const MOST_BARS = 20

type Props = { reports: Made[]; problem: string; onOpen: (report: Made) => void; onBack: () => void; onDelete: () => void }

/** How this learner's English changes, next to their own first chats. */
export function Progress({ reports, problem, onOpen, onBack, onDelete }: Props) {
  const [deleting, setDeleting] = useState(false)
  const phrases = learned(reports)
  const [chosen, setChosen] = useState<Track | null>(null)
  const track = chosen ?? mainTrack(reports)
  const compared = on(reports, track)
  const changes = habits(compared)
  const kind = track === 'talks' ? 'talk' : 'chat'
  const both = on(reports, 'chats').length > 0 && on(reports, 'talks').length > 0
  const { days } = streak()
  const lately = days > 0 && week()

  return (
    <main className="start report">
      <header>
        <Wordmark />
        {both && (
          <div className="switch" role="group" aria-label="What to look at">
            <button aria-pressed={track === 'chats'} onClick={() => setChosen('chats')}>
              Chats
            </button>
            <button aria-pressed={track === 'talks'} onClick={() => setChosen('talks')}>
              45s talks
            </button>
          </div>
        )}
        <div className="controls">
          <button onClick={onBack}>Back</button>
        </div>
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
              <Headline key={track} reports={compared.filter(spoke)} />
              {(lately || phrases.length > 0) && (
                <div className="kept">
                  {lately && (
                    <div className="streak">
                      <Week days={lately} />
                      <p>{days}-day streak</p>
                    </div>
                  )}
                  {phrases.length > 0 && (
                    <>
                      <p className="small">Phrases you remembered</p>
                      <ul className="phrases">
                        {phrases.map((phrase) => (
                          <li key={phrase} className="badge">
                            {phrase}
                          </li>
                        ))}
                      </ul>
                    </>
                  )}
                </div>
              )}
            </div>
          </div>

          <div className="findings">
            {changes.length > 0 && <Habits changes={changes} chats={firstAndLatest(compared)!.first.length} kind={kind} />}
            <Latest report={compared[0]} kind={kind} />
            <section>
              <h2>Your reports</h2>
              <p className="small">For each chat, the words you say without a long pause.</p>
              <ul className="past">
                {reports.map((report) => (
                  <li key={report.made}>
                    <button onClick={() => onOpen(report)}>
                      <span>
                        <span className="badge">{report.challenge ? '45s' : 'Chat'}</span> {titleOf(report)}
                      </span>
                      <span>{[dayOf(report), resultOf(report)].filter(Boolean).join(' · ')}</span>
                    </button>
                  </li>
                ))}
              </ul>
            </section>
            <details className="manage small">
              <summary>Manage data and privacy</summary>
              <p>
                <a href="/privacy.html">What we keep</a>
              </p>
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
                <button className="quiet" onClick={() => setDeleting(true)}>
                  Delete my reports
                </button>
              )}
            </details>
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
        You say <mark>{now} words</mark> without a long pause.
        {before !== undefined && (now === before ? ' The same as when you began.' : ` It was ${before} when you began.`)}
      </h1>
      <Bars reports={reports.slice(0, MOST_BARS).toReversed()} start={before} />
    </>
  )
}

/** The best thing to look at again from the newest one. Their voice is not kept, so there is nothing to play. */
function Latest({ report, kind }: { report?: Made; kind: string }) {
  if (!report) return null
  const mistake = report.mistakes.find((m) => m.fixed) ?? report.mistakes[0]
  const parts = (report.challenge?.second ?? report.challenge?.first)?.parts
  if (!mistake && !parts) return null
  return (
    <section>
      <h2>From your latest {kind}</h2>
      <div className="highlights">
        {mistake && (
          <div>
            <p>
              <span className="badge">{BADGES[mistake.topic]}</span>
              {mistake.fixed && <span className="fixed">✓ Fixed</span>}
            </p>
            <p>
              <Correction said={mistake.said} better={mistake.better} aloud={mistake.aloud} />
            </p>
          </div>
        )}
        {parts && (
          <div>
            <p className="small">What your talk had</p>
            <Parts had={parts} />
          </div>
        )}
      </div>
    </section>
  )
}

function resultOf(report: Made): string {
  const parts = (report.challenge?.second ?? report.challenge?.first)?.parts
  if (parts) return `${parts.length} of 4 parts`
  return !report.challenge && spoke(report) ? `${round(IN_ONE_GO.of(report.speech))} words` : ''
}

/** One bar for each chat, oldest first, and a line where they began. The note is about the chosen bar. */
function Bars({ reports, start }: { reports: (Made & { speech: NonNullable<Made['speech']> })[]; start?: number }) {
  const [chosen, setChosen] = useState<number | null>(null)
  const values = reports.map((r) => IN_ONE_GO.of(r.speech))
  const highest = Math.max(...values, start ?? 0)
  const shown = Math.min(chosen ?? values.length - 1, values.length - 1)
  const at = ((shown + 0.5) / values.length) * 100
  return (
    <figure className="bars">
      <figcaption style={{ left: `${at}%`, translate: `-${at}%` }}>
        {dayOf(reports[shown])} · {round(values[shown])} words · um and uh: {reports[shown].speech.fillers}
      </figcaption>
      <div onPointerLeave={() => setChosen(null)}>
        {reports.map((report, i) => (
          <button
            key={report.made}
            aria-label={`${dayOf(report)}: ${round(values[i])} words without a long pause`}
            aria-current={i === shown}
            onPointerEnter={() => setChosen(i)}
            onFocus={() => setChosen(i)}
            onBlur={() => setChosen(null)}
          >
            <span style={{ height: `${(100 * values[i]) / highest}%` }} />
          </button>
        ))}
        {start !== undefined && (
          <p className="began" style={{ bottom: `${(100 * start) / highest}%` }}>
            Start ({start})
          </p>
        )}
      </div>
    </figure>
  )
}

function Habits({ changes, chats, kind }: { changes: ReturnType<typeof habits>; chats: number; kind: string }) {
  const rate = ({ mistakes, answers }: Count) => (answers ? mistakes / answers : 0)
  const most = Math.max(...changes.flatMap(({ first, latest }) => [rate(first), rate(latest)]))
  const say = ({ mistakes, answers }: Count) => `${mistakes || 'None'} in ${answers} ${answers === 1 ? 'answer' : 'answers'}`
  return (
    <section>
      <h2>Mistakes, then and now</h2>
      <p className="small">
        {chats === 1 ? `Your first ${kind} and your latest` : `Your first ${chats} ${kind}s and your latest ${chats}`}
      </p>
      <ul className="habits">
        {changes.map(({ topic, first, latest }) => (
          <li key={topic}>
            <p>
              {TOPICS[topic]} {rate(latest) < rate(first) && <span className="badge good">Less often</span>}
            </p>
            {[first, latest].map((count, i) => (
              <p key={i} className="small">
                <span className="track" aria-hidden="true">
                  <span style={{ width: `${(100 * rate(count)) / most}%` }} />
                </span>
                {i ? 'Now' : 'Then'}: {say(count)}
              </p>
            ))}
          </li>
        ))}
      </ul>
    </section>
  )
}
