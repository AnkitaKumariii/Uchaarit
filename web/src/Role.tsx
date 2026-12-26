import { useState } from 'react'
import { keptResume, type Resume } from './resume'
import { ResumePicker } from './ResumePicker'
import { type Role, ROLES } from './roles'

type Props = { onPick: (role: Role, resume?: Resume) => void; onBack: () => void }

export function RolePicker({ onPick, onBack }: Props) {
  const [resume, setResume] = useState(keptResume)
  const [reading, setReading] = useState(false)

  return (
    <section className="roles">
      <ResumePicker resume={resume} onChange={setResume} onReading={setReading} />
      <h2 id="roles">Which job is the interview for?</h2>
      <nav aria-labelledby="roles">
        {ROLES.map(({ role, name }) => (
          <button key={role} disabled={reading} onClick={() => onPick(role, resume ?? undefined)}>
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
