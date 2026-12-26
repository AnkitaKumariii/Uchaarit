/** Which questions the coach has already opened with here, so that none comes back too soon. See server/openings.py. */

const KEY = 'uchaarit-deck'

/** Moves on to the next question each time it is called. */
export function nextCard(): string {
  let [shuffle, used] = [Math.floor(Math.random() * 1_000_000), 0]
  try {
    const kept = localStorage.getItem(KEY)?.match(/^(\d{1,6})\.(\d{1,5})$/)
    if (kept) [shuffle, used] = [Number(kept[1]), Number(kept[2]) + 1]
    localStorage.setItem(KEY, `${shuffle}.${used}`)
  } catch {
    // The browser does not allow it, so each chat gets a new shuffle.
  }
  return `${shuffle}.${used}`
}
