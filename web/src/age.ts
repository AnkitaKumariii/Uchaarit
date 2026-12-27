/** Are they 18 or older? Google allows its Gemini only for adults, so for anyone else Sarvam does that work.
 *  People with an account said so when they signed in. */

const KEY = 'uchaarit-adult'

let answer: boolean | null | undefined // For when the browser keeps nothing. Null if they have not said.
let withAccount = false

export function saidAdult(): boolean | null {
  if (answer !== undefined) return answer
  try {
    const kept = localStorage.getItem(KEY)
    return (answer = kept === 'yes' ? true : kept === 'no' ? false : null)
  } catch {
    return null
  }
}

export function keepAge(adult: boolean) {
  answer = adult
  try {
    localStorage.setItem(KEY, adult ? 'yes' : 'no')
  } catch {
    // It still counts until the page is closed.
  }
}

export function signedIn(now: boolean) {
  withAccount = now
}

export const isAdult = () => withAccount || saidAdult() === true
