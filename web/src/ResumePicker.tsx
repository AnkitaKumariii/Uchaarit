import { type ChangeEvent, useEffect, useRef, useState } from 'react'
import { found, keepResume, KINDS, readResume, type Resume } from './resume'

type Props = { resume: Resume | null; onChange: (resume: Resume | null) => void; onReading: (reading: boolean) => void }

/** For a mock interview about what they have done themselves. They can always go on without it. */
export function ResumePicker({ resume, onChange, onReading }: Props) {
  const [problem, setProblem] = useState('')
  const [reading, setReading] = useState<AbortController | null>(null)
  const input = useRef<HTMLInputElement>(null)
  useEffect(() => () => reading?.abort(), [reading])

  const busy = (now: AbortController | null) => {
    setReading(now)
    onReading(now !== null)
  }
  const keep = (now: Resume | null) => {
    keepResume(now)
    onChange(now)
  }
  const choose = async ({ target }: ChangeEvent<HTMLInputElement>) => {
    const file = target.files?.[0]
    target.value = '' // So that choosing the same file again works.
    if (!file) return
    const stop = new AbortController()
    setProblem('')
    busy(stop)
    try {
      const now = await readResume(file, stop.signal)
      if (!stop.signal.aborted) keep(now)
    } catch (error) {
      if (!stop.signal.aborted) setProblem((error as Error).message)
    }
    if (!stop.signal.aborted) busy(null)
  }

  if (resume)
    return (
      <section className="resume" aria-label="Your resume">
        <p role="status">The interviewer can ask about:</p>
        <ul>
          {found(resume).map((name) => (
            <li key={name}>{name}</li>
          ))}
        </ul>
        <p className="small">
          It takes about 10 minutes, and most questions follow up on what you say. The interviewer won't stop to correct you.
          Afterwards, your report shows what came across.
        </p>
        <button className="quiet" onClick={() => keep(null)}>
          Remove my resume
        </button>
      </section>
    )

  return (
    <section className="resume" aria-label="Your resume">
      {reading ? (
        <>
          <p role="status">Reading your resume. This can take up to a minute.</p>
          <button
            className="quiet"
            onClick={() => {
              reading.abort()
              busy(null)
            }}
          >
            Cancel
          </button>
        </>
      ) : (
        <>
          <p>Want questions about your own projects and jobs?</p>
          <button onClick={() => input.current?.click()}>Add your resume</button>
          <input ref={input} type="file" accept={KINDS} hidden onChange={choose} />
          {problem && (
            <p className="notice" role="alert">
              {problem}
            </p>
          )}
          <p className="small">
            A PDF or a clear photo. We read the first two pages. The file goes to Sarvam to be read, and Sarvam can keep it for
            up to 45 days. We don't save it. Google's Gemini may get short notes on your projects,
            jobs and skills to write the questions. <a href="/privacy.html#resume">More about this</a>
          </p>
        </>
      )}
    </section>
  )
}
