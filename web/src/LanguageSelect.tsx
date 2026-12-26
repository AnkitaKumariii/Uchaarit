import { LANGUAGES } from './languages'

type Props = {
  label: string // For screen readers.
  placeholder?: string // Shown while no language is chosen.
  value?: string
  disabled?: boolean
  onChoose: (code: string) => void
}

export function LanguageSelect({ label, placeholder, value = '', disabled, onChoose }: Props) {
  return (
    <select aria-label={label} disabled={disabled} value={value} onChange={(event) => onChoose(event.target.value)}>
      {!value && (
        <option value="" disabled>
          {placeholder}
        </option>
      )}
      {LANGUAGES.map(({ code, name, own }) => (
        <option key={code} value={code}>
          {name} · {own}
        </option>
      ))}
    </select>
  )
}
