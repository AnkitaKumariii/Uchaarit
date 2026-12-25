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

export function nameOf(code: string): string {
  return LANGUAGES.find((language) => language.code === code)?.name ?? 'your language'
}
