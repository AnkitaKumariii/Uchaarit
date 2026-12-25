import { useState } from 'react'
import { LANGUAGES, nameOf } from './languages'

const REMEMBERED = 'own-language'

/** For when they are stuck. It remembers their language, so the next time takes one tap. */
export function OwnLanguage({ disabled, onChoose }: { disabled: boolean; onChoose: (code: string) => void }) {
  const [code, setCode] = useState(() => {
    const saved = localStorage.getItem(REMEMBERED)
    return LANGUAGES.some((language) => language.code === saved) ? saved! : ''
  })

  const choose = (chosen: string) => {
    localStorage.setItem(REMEMBERED, chosen)
    setCode(chosen)
    onChoose(chosen)
  }

  return (
    <div className="own-language">
      {code && (
        <button className="quiet" disabled={disabled} onClick={() => onChoose(code)}>
          Say it in {nameOf(code)}
        </button>
      )}
      <select
        aria-label="Say it in your language"
        disabled={disabled}
        value=""
        onChange={(event) => choose(event.target.value)}
      >
        <option value="" disabled>
          {code ? 'Change' : 'Stuck? Say it in your language'}
        </option>
        {LANGUAGES.map(({ code, name, own }) => (
          <option key={code} value={code}>
            {name} · {own}
          </option>
        ))}
      </select>
    </div>
  )
}
