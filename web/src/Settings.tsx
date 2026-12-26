import { useState } from 'react'
import { keep, LEVELS, type Settings, settings, SPEEDS } from './settings'

type Props = { onChange?: (setting: keyof Settings, choice: string) => void }

/** The learner's level and the coach's speed. This browser remembers them. */
export function CoachSettings({ onChange }: Props) {
  const [now, setNow] = useState(settings)

  const choose = (changes: Partial<Settings>) => {
    setNow(keep(changes))
    for (const [setting, choice] of Object.entries(changes)) onChange?.(setting as keyof Settings, choice)
  }

  return (
    <section className="settings" aria-label="Settings">
      <Choice name="Your English" options={LEVELS} chosen={now.level} onChoose={(level) => choose({ level })} />
      <p className="small">{LEVELS[now.level].about}</p>
      <Choice name="Coach's speed" options={SPEEDS} chosen={now.speed} onChoose={(speed) => choose({ speed })} />
    </section>
  )
}

type ChoiceProps<Key extends string> = {
  name: string
  options: Record<Key, { name: string }>
  chosen: Key
  onChoose: (key: Key) => void
}

function Choice<Key extends string>({ name, options, chosen, onChoose }: ChoiceProps<Key>) {
  return (
    <div role="group" aria-label={name}>
      <span>{name}</span>
      {(Object.keys(options) as Key[]).map((key) => (
        <button key={key} aria-pressed={key === chosen} onClick={() => onChoose(key)}>
          {options[key].name}
        </button>
      ))}
    </div>
  )
}
