import type { Fix, Mode } from './useConversation'

/** What this browser remembers between chats: mistakes that were put right, and the streak.
 *  There are no accounts, so nothing here is kept on the server. */

export type Phrase = {
  said: string
  better: string
  aloud: string
  mode: Mode // The kind of chat it came from.
  due: number // The day it comes back. Days are whole numbers, by the learner's own calendar.
  recalled: number // How many times they got it right on a later day.
}

type Memory = { phrases: Phrase[]; streak: number; lastDay: number }

const KEY = 'uchaarit-memory'
const EMPTY: Memory = { phrases: [], streak: 0, lastDay: 0 }
const DAYS_UNTIL_NEXT = [3, 7] // After it is right once, then twice. After the third time it is learned.
const MOST_PHRASES = 20
const COVERED = 2 // Days since the last chat that keep the streak: one missed day is covered.

export function today(now = new Date()): number {
  return Math.floor((now.getTime() - now.getTimezoneOffset() * 60_000) / 86_400_000)
}

function load(): Memory {
  try {
    return { ...EMPTY, ...JSON.parse(localStorage.getItem(KEY) ?? '{}') }
  } catch {
    return EMPTY
  }
}

function save(changes: Partial<Memory>) {
  try {
    localStorage.setItem(KEY, JSON.stringify({ ...load(), ...changes }))
  } catch {
    // The browser is full or does not allow it. The chat works without it.
  }
}

export function forget() {
  localStorage.removeItem(KEY)
}

/** Have they never answered here, or asked to be forgotten? */
export function isNew(): boolean {
  return load().lastDay === 0
}

/** The phrase that comes back first. Of those for the same day, the newest. */
export function next(): Phrase | undefined {
  return load().phrases.reduce<Phrase | undefined>((first, p) => (first && first.due < p.due ? first : p), undefined)
}

export function due(): Phrase | undefined {
  const phrase = next()
  return phrase && phrase.due <= today() ? phrase : undefined
}

/** What the server needs to ask a new question with it. See server/bring_back.py. */
export function bringBack({ said, better, aloud }: Phrase): string {
  return JSON.stringify({ said, better, aloud })
}

const same = (a: { better: string }, b: { better: string }) => a.better.toLowerCase() === b.better.toLowerCase()

/** Keep a mistake for tomorrow. A fuller way to say a short answer is not a mistake, so it does not come back. */
export function remember({ said, better, aloud }: Fix, mode: Mode) {
  if (!said) return
  const phrase = { said, better, aloud, mode, due: today() + 1, recalled: 0 }
  save({ phrases: [...load().phrases.filter((p) => !same(p, phrase)), phrase].slice(-MOST_PHRASES) })
}

/** One spoken answer keeps the streak. If a phrase was due, it has now had its turn and waits until tomorrow. */
export function answered(phrase?: Phrase) {
  const { phrases, streak, lastDay } = load()
  const day = today()
  save({
    streak: day === lastDay ? streak : day - lastDay <= COVERED ? streak + 1 : 1,
    lastDay: day,
    phrases: phrases.map((p) => (phrase && same(p, phrase) && p.due <= day ? { ...p, due: day + 1 } : p)),
  })
}

/** They got it right, so it comes back later, or not at all once it is learned. Trying it early changes nothing. */
export function recalled(phrase: Phrase) {
  if (phrase.due > today()) return
  const days = DAYS_UNTIL_NEXT[phrase.recalled]
  const later = { ...phrase, recalled: phrase.recalled + 1, due: today() + days }
  save({ phrases: load().phrases.flatMap((p) => (!same(p, phrase) ? p : days ? later : [])) })
}

/** The streak while it is alive, and whether a missed day was covered. */
export function streak(): { days: number; covered: boolean } {
  const { streak, lastDay } = load()
  const since = today() - lastDay
  return { days: since <= COVERED ? streak : 0, covered: since === COVERED }
}
