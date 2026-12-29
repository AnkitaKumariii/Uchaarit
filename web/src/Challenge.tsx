import { type FormEvent, type ReactNode, useState } from 'react'
import { AREAS, type Choice, findTopic, lastChoice, type Level, LEVELS, PARTS, SECONDS, type Topic } from './topics'
import { Company } from './CoachFace'
import { Mascot } from './Mascot'
import { Ring } from './Ring'
import type { Report as Made } from './reports'
import { Report } from './Report'
import { useChallenge } from './useChallenge'
import type { Result } from './useConversation'
import { VoiceGrid } from './VoiceGrid'

const THINK = 15 // Seconds, for those who start right away or speak a second time.
const GET_READY = 3 // Seconds, for those who prepared.
const NEARLY = 10 // Seconds left when it is time for the ending.

type Props = {
  today?: Topic // They took the topic of the day.
  counts: boolean // A whole talk counts for their New Year challenge.
  onFirstTalk: () => void
  onLeave: () => void
  afterReport: (result: Result) => ReactNode
}

/** Speak on one topic for 45 seconds, see a report, and speak on it once more. */
export function Challenge({ today, counts, onFirstTalk, onLeave, afterReport }: Props) {
  const [topic, setTopic] = useState<Topic | null>(today ?? null)
  const [choice, setChoice] = useState(lastChoice)
  const [swapped, setSwapped] = useState(false)
  const [preparing, setPreparing] = useState(false)
  const [finding, setFinding] = useState(false)
  const [problem, setProblem] = useState('')
  const [thinkFor, setThinkFor] = useState(THINK)
  const talk = useChallenge(topic, onFirstTalk)
  const { stage, left, text, result } = talk

  const take = (seconds: number) => {
    setThinkFor(seconds)
    void talk.take(seconds)
  }

  const find = async (wanted: Choice, besides?: string) => {
    setFinding(true)
    setProblem('')
    try {
      const found = await findTopic(wanted, besides)
      talk.leave() // The coach may still hold the topic before this one.
      setTopic(found)
      setSwapped(besides !== undefined)
    } catch (error) {
      setProblem((error as Error).message)
    }
    setFinding(false)
  }

  if (stage === 'report' && result)
    return (
      <Report report={result.report} earlier={[]} fresh message={text} audio={talk.audio}>
        {talk.open && (
          <button className="main" onClick={() => take(THINK)}>
            Try this topic again
          </button>
        )}
        {afterReport(result)}
      </Report>
    )

  if (stage === 'care')
    return (
      <main className="start">
        <div className="choose">
          <p className="question">{text}</p>
          <div className="ready">
            <button onClick={onLeave}>Back to the start</button>
          </div>
        </div>
      </main>
    )

  if (topic && stage !== 'ready')
    return (
      <main className="talk" data-turn={stage === 'speaking' ? 'listening' : 'thinking'}>
        <header>
          <p className="status" role="status">
            {stage === 'connecting' && 'Connecting'}
            {stage === 'thinking' && 'Think. You start when this reaches zero.'}
            {stage === 'speaking' && (left > NEARLY ? 'Speak now. Pauses are fine.' : 'Nearly there. Bring your talk to an end.')}
            {stage === 'writing' && 'You did it'}
          </p>
          <div className="controls">
            <span className="badge">Take {result ? 2 : 1} of 2</span>
            <button onClick={talk.leave}>Stop</button>
          </div>
        </header>
        <section className="stage">
          <div className="coach">
            <p>{stage === 'writing' ? 'Writing your report' : topic.text}</p>
          </div>
          {(stage === 'thinking' || stage === 'speaking') && (
            <Ring key={stage} left={left} of={stage === 'speaking' ? SECONDS : thinkFor} nearly={stage === 'speaking' && left <= NEARLY} />
          )}
          {stage === 'thinking' ? (
            <Tips of={result?.report ?? null} />
          ) : (
            <div className="voices">
              <VoiceGrid level={talk.level} speaker={stage === 'speaking' ? 'you' : 'coach'} />
              <Company mood={stage === 'speaking' ? 'listening' : stage === 'writing' ? 'thinking' : 'greeting'} level={talk.level} />
            </div>
          )}
          {stage === 'thinking' && (
            <button className="main" onClick={talk.speak}>
              Start now
            </button>
          )}
          {stage === 'speaking' && (
            // Only a reminder. Nobody knows which parts they have said until the talk is checked.
            <ol className="pace" aria-label="The parts of a good talk">
              {PARTS.map(({ part, short }) => (
                <li key={part} data-now={part === 'ending' && left <= NEARLY}>
                  {short}
                </li>
              ))}
            </ol>
          )}
          {stage === 'speaking' && (
            <button className="main" onClick={talk.finish} disabled={left > SECONDS - 5}>
              I'm done
            </button>
          )}
          {stage === 'speaking' && <p className="hint finish">{left <= NEARLY && 'Finish with "So that is why..."'}</p>}
        </section>
      </main>
    )

  return (
    <main className="start">
      <header>
        <p className="title">45-second talk</p>
        <button className="end" onClick={onLeave}>
          Back
        </button>
      </header>
      <div className="split">
        <div className="choose">
          {topic ? (
            <>
              <p className="small">
                {topic.area}, {topic.level}
              </p>
              <h1 className="topic">{topic.text}</h1>
              {(problem || text) && (
                <p className="notice" role="alert">
                  {problem || text}
                </p>
              )}
              <nav aria-label="How to begin">
                {preparing ? (
                  <button className="main" onClick={() => take(GET_READY)}>
                    I'm ready to speak
                  </button>
                ) : (
                  <>
                    <button className="main" onClick={() => take(THINK)}>
                      Start right away
                    </button>
                    <button onClick={() => setPreparing(true)}>Prepare first</button>
                  </>
                )}
              </nav>
              <p className="small">
                {preparing
                  ? 'Take all the time you need. Then speak for 45 seconds without reading.'
                  : 'You get 15 seconds to think, then 45 seconds to speak.'}{' '}
                Your browser may ask for the microphone.
              </p>
              {counts && <p className="small">Go on for the full 45 seconds, and today counts for your New Year challenge.</p>}
              <div className="ready">
                {!swapped && (
                  <button
                    className="quiet"
                    disabled={finding}
                    onClick={() => find(topic === today ? { area: 'general', level: topic.level as Level } : choice, topic.text)}
                  >
                    {finding ? 'Finding another' : 'Give me another topic'}
                  </button>
                )}
                <button
                  className="quiet"
                  onClick={() => {
                    talk.leave()
                    setTopic(null)
                    setPreparing(false)
                  }}
                >
                  Choose another subject
                </button>
              </div>
            </>
          ) : (
            <Chooser choice={choice} onChange={setChoice} finding={finding} problem={problem} onFind={() => find(choice)} />
          )}
        </div>
        <div className="panel">
          {!topic && <Mascot />}
          {topic ? preparing ? <Notes topic={topic} /> : <Shape /> : <Steps />}
        </div>
      </div>
    </main>
  )
}

type ChooserProps = { choice: Choice; onChange: (choice: Choice) => void; finding: boolean; problem: string; onFind: () => void }

function Chooser({ choice, onChange, finding, problem, onFind }: ChooserProps) {
  const listed = AREAS.some(({ area }) => area === choice.area)
  const submit = (event: FormEvent) => {
    event.preventDefault()
    onFind()
  }
  return (
    <form className="roles" onSubmit={submit}>
      <h1 className="topic">What do you want to speak about?</h1>
      <nav aria-label="Subjects">
        {AREAS.map(({ area, name }) => (
          <button key={area} type="button" aria-pressed={choice.area === area} onClick={() => onChange({ ...choice, area })}>
            {name}
          </button>
        ))}
      </nav>
      <label className="own-area">
        Or type your own
        <input
          value={listed ? '' : choice.area}
          maxLength={40}
          placeholder="Nursing, civil engineering, cricket"
          onChange={(event) => onChange({ ...choice, area: event.target.value })}
        />
      </label>
      <nav aria-label="Level">
        {LEVELS.map((level) => (
          <button key={level} type="button" aria-pressed={choice.level === level} onClick={() => onChange({ ...choice, level })}>
            {level[0].toUpperCase() + level.slice(1)}
          </button>
        ))}
      </nav>
      {problem && (
        <p className="notice" role="alert">
          {problem}
        </p>
      )}
      <button className="main" disabled={finding || choice.area.trim().length < 2}>
        {finding ? 'Finding a topic' : 'Get a topic'}
      </button>
    </form>
  )
}

function Steps() {
  return (
    <ol className="steps">
      <li>Get a random topic in your subject.</li>
      <li>Prepare with key points and useful words, or start right away.</li>
      <li>Speak for 45 seconds. The coach stays silent, even when you pause.</li>
      <li>See your report, then speak on the same topic again and compare.</li>
    </ol>
  )
}

function Shape() {
  return (
    <div className="notes">
      <h2>What a good short talk has</h2>
      <dl>
        {PARTS.map(({ part, name, tip }) => (
          <div key={part}>
            <dt>{name}</dt>
            <dd>{tip}</dd>
          </div>
        ))}
      </dl>
    </div>
  )
}

function Notes({ topic: { points, words } }: { topic: Topic }) {
  return (
    <div className="notes">
      <h2>{points[0]?.endsWith('?') ? 'Questions to answer' : 'Points you could make'}</h2>
      <ul>
        {points.map((point) => (
          <li key={point}>{point}</li>
        ))}
      </ul>
      {words.length > 0 && (
        <>
          <h2>Useful words</h2>
          <dl>
            {words.map((entry) => {
              const [word, meaning] = entry.split(': ')
              return (
                <div key={entry}>
                  <dt>{word}</dt>
                  {meaning && <dd>{meaning}</dd>}
                </div>
              )
            })}
          </dl>
        </>
      )}
      <p className="small">Put it together: your point, a reason, an example, an ending.</p>
    </div>
  )
}

/** Small hints before the first take. Before the second, what the first one missed. */
function Tips({ of: report }: { of: Made | null }) {
  const challenge = report?.challenge
  const missing = PARTS.filter(({ part }) => challenge?.first.parts && !challenge.first.parts.includes(part)).map(({ tip }) => tip)
  const toAdd = challenge?.points.find((_, i) => challenge.first.covered && !challenge.first.covered.includes(i))
  const better = report?.mistakes[0]?.aloud
  const tips = [...missing.slice(0, 2), ...(toAdd ? [`You could add: ${toAdd}`] : []), ...(better ? [`Say it like this: ${better}`] : [])]
  return (
    <ul className="tips">
      {(tips.length ? tips : ['Your point', 'A reason', 'An example']).map((tip) => (
        <li key={tip}>{tip}</li>
      ))}
    </ul>
  )
}
