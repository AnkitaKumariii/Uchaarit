import { useState } from 'react'
import { isAdult, keepAge, saidAdult } from './age'
import { keptResume, type Resume } from './resume'
import { ResumePicker } from './ResumePicker'
import { type Role, ROLES } from './roles'
import { INTERVIEWER } from './situations'
import { Table } from './Table'

type Props = { onPick: (role: Role, resume?: Resume) => void; onBack: () => void }

export function RolePicker({ onPick, onBack }: Props) {
  const [resume, setResume] = useState(keptResume)
  const [reading, setReading] = useState(false)
  const [known] = useState(isAdult) // Then there is nothing to ask.
  const [adult, setAdult] = useState(saidAdult) // Null until they say.
  const say = (now: boolean) => {
    keepAge(now)
    setAdult(now)
  }

  return (
    <section className="roles">
      <Table names={INTERVIEWER} />
      <ResumePicker resume={resume} onChange={setResume} onReading={setReading} />
      {!known && (
        <div className="age">
          <label>
            <input type="checkbox" checked={adult === true} onChange={(event) => say(event.target.checked)} />
            I am 18 or older
          </label>
          {adult === false ? (
            <p className="small">That's fine. Sarvam writes your questions, and nothing goes to Google's Gemini.</p>
          ) : (
            <p className="small">
              Google's Gemini can write your questions, but only for adults.{' '}
              {adult === null && (
                <button className="link" onClick={() => say(false)}>
                  I'm under 18
                </button>
              )}
            </p>
          )}
        </div>
      )}
      <h2 id="roles">Which job is the interview for?</h2>
      <nav aria-labelledby="roles">
        {ROLES.map(({ role, name }) => (
          <button key={role} disabled={reading || (!known && adult === null)} onClick={() => onPick(role, resume ?? undefined)}>
            {name}
          </button>
        ))}
      </nav>
      <button className="quiet" onClick={onBack}>
        Back
      </button>
    </section>
  )
}
