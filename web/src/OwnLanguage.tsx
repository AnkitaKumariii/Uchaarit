import { LanguageSelect } from './LanguageSelect'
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
      <LanguageSelect
        label="Say it in your language"
        placeholder={mine ? 'Change' : 'Stuck? Say it in your language'}
        disabled={disabled}
        onChoose={onChoose}
      />
    </div>
  )
}
