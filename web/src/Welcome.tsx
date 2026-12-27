import { useState } from 'react'
import { MicCheck } from './MicCheck'
import { RolePicker } from './Role'
import type { Resume } from './resume'
import type { Role } from './roles'
import type { Mode, Options } from './useConversation'

// The server has the first question and the starters for each, in server/first_win.py.
export type Goal = 'campus' | 'first-job' | 'job-switch' | 'everyday'

const GOALS: { goal: Goal; name: string; about: string; mode: Mode }[] = [
  { goal: 'campus', name: 'Campus placement', about: 'What companies ask students in the first round', mode: 'interview' },
  { goal: 'first-job', name: 'My first job', about: 'Introduce yourself and say what you can do', mode: 'interview' },
  { goal: 'job-switch', name: 'A job switch', about: 'Your work so far, and why you want to move', mode: 'interview' },
  { goal: 'everyday', name: 'Everyday English', about: 'An easy talk about daily life', mode: 'everyday' },
]

/** For someone who has never answered here: what they are preparing for, then why the microphone is needed. */
export function Welcome({ onStart }: { onStart: (mode: Mode, options: Options) => void }) {
  const [chosen, setChosen] = useState<(typeof GOALS)[number] | null>(null)
  const [role, setRole] = useState<Role>()
  const [resume, setResume] = useState<Resume>()
  const back = () => {
    setChosen(null)
    setRole(undefined)
  }

  if (!chosen)
    return (
      <>
        <Steps now="Goal" />
        <h2 id="goals">What are you preparing for?</h2>
        <nav className="goals" aria-labelledby="goals">
          {GOALS.map((option) => (
            <button key={option.goal} onClick={() => setChosen(option)}>
              <span>
                {option.name}
                <small>{option.about}</small>
              </span>
              <span aria-hidden="true">→</span>
            </button>
          ))}
        </nav>
      </>
    )

  if (chosen.mode === 'interview' && !role)
    return (
      <>
        <Steps now="Job" />
        <RolePicker
          onPick={(role, resume) => {
            setRole(role)
            setResume(resume)
          }}
          onBack={back}
        />
      </>
    )

  return (
    <>
      <Steps now="Speak" job={chosen.mode === 'interview'} />
      <h2>Start with one easy question</h2>
      <p>Answer it, get one thing to improve, and say it again. Then hear the difference. It takes about 90 seconds.</p>
      <p className="small">The coach needs your microphone to hear you, so your browser will ask for it next.</p>
      <div className="ready">
        <button className="main" autoFocus onClick={() => onStart(chosen.mode, { goal: chosen.goal, role, resume })}>
          Tap to speak
        </button>
        <button className="quiet" onClick={back}>
          Back
        </button>
      </div>
      <MicCheck />
    </>
  )
}

/** Where they are on the way to the first question. Everyday English needs no job. */
function Steps({ now, job = true }: { now: 'Goal' | 'Job' | 'Speak'; job?: boolean }) {
  return (
    <ol className="way" aria-label="Steps">
      {['Goal', ...(job ? ['Job'] : []), 'Speak'].map((name) => (
        <li key={name} aria-current={name === now ? 'step' : undefined}>
          {name}
        </li>
      ))}
    </ol>
  )
}
