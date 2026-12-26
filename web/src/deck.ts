/** Which questions and topics this browser has already had, so that none comes back too soon. See server/openings.py. */

const KEY = 'uchaarit-deck'

/** Moves on to the next card each time it is called. Each pile has its own order. */
export function nextCard(pile = ''): string {
  const key = KEY + pile
  let [shuffle, used] = [Math.floor(Math.random() * 1_000_000), 0]
  try {
    const kept = localStorage.getItem(key)?.match(/^(\d{1,6})\.(\d{1,5})$/)
    if (kept) [shuffle, used] = [Number(kept[1]), Number(kept[2]) + 1]
    localStorage.setItem(key, `${shuffle}.${used}`)
  } catch {
    // The browser does not allow it, so each chat gets a new shuffle.
  }
  return `${shuffle}.${used}`
}
