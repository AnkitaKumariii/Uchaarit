import { LanguagePicker } from './LanguagePicker'
import { nameOf } from './languages'

type Props = {
  mine: string // Empty until they pick one.
  disabled: boolean
  onChoose: (code: string) => void
}

/** For when they are stuck: they say it in their language and get it back in English. */
export function OwnLanguage({ mine, disabled, onChoose }: Props) {
  return (
    <div className="own-language">
      {mine && (
        <button disabled={disabled} onClick={() => onChoose(mine)}>
          Stuck?<i> Say it in {nameOf(mine)}</i>
        </button>
      )}
      <LanguagePicker label={mine ? 'Say it in another language' : 'Say it in your language'} value={mine} disabled={disabled} onChoose={onChoose}>
        {mine ? (
          <Down />
        ) : (
          <>
            Stuck?<i> Say it in your language</i>
          </>
        )}
      </LanguagePicker>
    </div>
  )
}

function Down() {
  return (
    <svg viewBox="0 0 10 6" aria-hidden="true">
      <path d="m1 1 4 4 4-4" />
    </svg>
  )
}
