// The server has the same list, in server/own_language.py.
export const LANGUAGES = [
  { code: 'hi-IN', name: 'Hindi', own: 'हिन्दी' },
  { code: 'bn-IN', name: 'Bengali', own: 'বাংলা' },
  { code: 'gu-IN', name: 'Gujarati', own: 'ગુજરાતી' },
  { code: 'kn-IN', name: 'Kannada', own: 'ಕನ್ನಡ' },
  { code: 'ml-IN', name: 'Malayalam', own: 'മലയാളം' },
  { code: 'mr-IN', name: 'Marathi', own: 'मराठी' },
  { code: 'od-IN', name: 'Odia', own: 'ଓଡ଼ିଆ' },
  { code: 'pa-IN', name: 'Punjabi', own: 'ਪੰਜਾਬੀ' },
  { code: 'ta-IN', name: 'Tamil', own: 'தமிழ்' },
  { code: 'te-IN', name: 'Telugu', own: 'తెలుగు' },
]

const REMEMBERED = 'own-language'

/** Their language, once they have picked it anywhere in the app. Empty until then. */
export function myLanguage(): string {
  const saved = localStorage.getItem(REMEMBERED)
  return LANGUAGES.some((language) => language.code === saved) ? saved! : ''
}

export function rememberLanguage(code: string) {
  localStorage.setItem(REMEMBERED, code)
}

export function nameOf(code: string): string {
  return LANGUAGES.find((language) => language.code === code)?.name ?? 'your language'
}

/** Its name in its own script. */
export function ownNameOf(code: string): string {
  return LANGUAGES.find((language) => language.code === code)?.own ?? 'my language'
}
