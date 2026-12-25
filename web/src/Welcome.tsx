import { useState } from 'react'
import type { Mode } from './useConversation'

// The server has the first question and the starters for each, in server/first_win.py.
export type Goal = 'campus' | 'first-job' | 'job-switch' | 'everyday'

const GOALS: { goal: Goal; name: string; mode: Mode }[] = [
  { goal: 'campus', name: 'Campus placement', mode: 'interview' },
  { goal: 'first-job', name: 'My first job', mode: 'interview' },
  { goal: 'job-switch', name: 'A job switch', mode: 'interview' },
  { goal: 'everyday', name: 'Everyday English', mode: 'everyday' },
]

/** For someone who has never answered here: what they are preparing for, then why the microphone is needed. */
export function Welcome({ onStart }: { onStart: (mode: Mode, goal: Goal) => void }) {
  const [chosen, setChosen] = useState<(typeof GOALS)[number] | null>(null)

  if (!chosen)
    return (
      <>
        <h2 id="goals">What are you preparing for?</h2>
        <nav className="goals" aria-labelledby="goals">
          {GOALS.map((option) => (
            <button key={option.goal} onClick={() => setChosen(option)}>
              {option.name}
              <span aria-hidden="true">→</span>
            </button>
          ))}
        </nav>
      </>
    )

  return (
    <>
      <h2>Start with one easy question</h2>
      <p>Answer it, get one thing to say better, and say it again. Then hear the difference. It takes about 90 seconds.</p>
      <p className="small">The coach needs your microphone to hear you, so your browser will ask for it next.</p>
      <div className="ready">
        <button className="main" autoFocus onClick={() => onStart(chosen.mode, chosen.goal)}>
          Tap to speak
        </button>
        <button className="quiet" onClick={() => setChosen(null)}>
          Back
        </button>
      </div>
    </>
  )
}
