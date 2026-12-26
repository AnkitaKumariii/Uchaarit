import { type ReactNode, useId } from 'react'
import { LANGUAGES } from './languages'

type Props = {
  label: string // What picking one does.
  value?: string
  disabled?: boolean
  onChoose: (code: string) => void
  children: ReactNode // What the button shows.
}

/** A button that opens the list of languages, each in its own script. */
export function LanguagePicker({ label, value, disabled, onChoose, children }: Props) {
  const id = useId()
  return (
    <>
      <button type="button" popoverTarget={id} disabled={disabled} aria-label={label} title={label}>
        {children}
      </button>
      <div id={id} popover="auto" className="languages" role="group" aria-label={label}>
        <p>{label}</p>
        <div>
          {LANGUAGES.map(({ code, name, own }) => (
            <button
              key={code}
              type="button"
              popoverTarget={id}
              popoverTargetAction="hide"
              aria-pressed={code === value}
              onClick={() => onChoose(code)}
            >
              <span lang={code}>{own}</span> <small>{name}</small>
            </button>
          ))}
        </div>
      </div>
    </>
  )
}
