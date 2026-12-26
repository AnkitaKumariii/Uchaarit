import { LanguagePicker } from './LanguagePicker'
import { nameOf, ownNameOf } from './languages'
import type { InMyLanguage } from './useConversation'

type Props = {
  text: string // The coach's last words.
  mine: string // Empty until they pick a language.
  translation: InMyLanguage | null
  onTranslate: (code: string) => void
  onHide: () => void
}

/** The coach's last words, with an icon that shows them in the learner's language. The first tap asks which one. */
export function Translate({ text, mine, translation, onTranslate, onHide }: Props) {
  const open = !!translation && translation.text !== '' // After a failure, the next tap tries again.
  const label = open ? 'Hide the translation' : `Translate to ${mine ? nameOf(mine) : 'your language'}`
  return (
    <>
      <div>
        {text}{' '}
        <span className="translate">
          {mine ? (
            <button aria-label={label} title={label} aria-expanded={open} onClick={() => (open ? onHide() : onTranslate(mine))}>
              <Icon />
              <span lang={mine}>{ownNameOf(mine)}</span>
            </button>
          ) : (
            <LanguagePicker label={label} onChoose={onTranslate}>
              <Icon />
            </LanguagePicker>
          )}
        </span>
      </div>
      {translation && (
        <div className="translation" role="status">
          <p lang={translation.text ? translation.language : undefined}>
            {translation.text ?? 'Translating'}
            {translation.text === '' && 'That did not work. Tap the icon to try again.'}
          </p>
          {translation.text && (
            <LanguagePicker label="Translate to another language" value={translation.language} onChoose={onTranslate}>
              Another language
            </LanguagePicker>
          )}
        </div>
      )}
    </>
  )
}

function Icon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M3 5.5h10M8 3v2.5M11 5.5c-.8 3.6-3.4 6.4-7 8M5.2 8.5c1.2 2.2 3 3.9 5.3 5M11.5 21l4.5-10.5L20.5 21M13 17.5h6" />
    </svg>
  )
}
