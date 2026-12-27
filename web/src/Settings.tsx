import { useSyncExternalStore } from 'react'
import { follow, keep, LEVELS, settings, SOUNDS, SPEEDS } from './settings'
import { useSoundSets } from './sounds'

/** The learner's level, the coach's speed and whether to check pronunciation. This browser remembers them. */
function CoachSettings() {
  const now = useSyncExternalStore(follow, settings)
  const canCheck = useSoundSets().length > 0

  return (
    <section className="settings" aria-label="Settings">
      <Choice name="Your English" options={LEVELS} chosen={now.level} onChoose={(level) => keep({ level })} />
      <p className="small">{LEVELS[now.level].about}</p>
      <Choice name="Coach's speed" options={SPEEDS} chosen={now.speed} onChoose={(speed) => keep({ speed })} />
      {canCheck && (
        <>
          <Choice name="Check my pronunciation" options={SOUNDS} chosen={now.sounds} onChoose={(sounds) => keep({ sounds })} />
          <p className="small">
            {now.sounds === 'on'
              ? 'On. Your answers in a chat also go to Microsoft Azure, which says that it does not keep them.'
              : 'In a chat, find out which words had a wrong sound.'}
          </p>
        </>
      )}
    </section>
  )
}

/** The button that opens them. On the start page it also says what is chosen, where there is room. */
export function SettingsMenu({ note, short }: { note?: string; short?: boolean }) {
  const { level, speed, sounds } = useSyncExternalStore(follow, settings)
  const checking = useSoundSets().length > 0 && sounds === 'on' ? ', checking pronunciation' : ''
  const chosen = `${LEVELS[level].name}, ${SPEEDS[speed].name.toLowerCase()} speed${checking}`
  return (
    <>
      <button className="settings-button" popoverTarget="settings" aria-label={`Settings: ${chosen}`}>
        <svg viewBox="0 0 20 20" aria-hidden="true">
          <path d="M2 6h9m5 0h2M2 14h2m5 0h9" />
          <circle cx="13.5" cy="6" r="2.5" />
          <circle cx="6.5" cy="14" r="2.5" />
        </svg>
        {!short && <span>{chosen}</span>}
      </button>
      <div id="settings" popover="auto">
        <CoachSettings />
        {note && <p className="small">{note}</p>}
      </div>
    </>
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
