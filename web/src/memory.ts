import type { Fix, Talk } from './useConversation'

/** What this browser remembers between chats: mistakes that were put right, and the streak.
 *  For someone who is signed in, account.ts keeps it in step with their account. */

export type Phrase = {
  said: string
  better: string
  aloud: string
  mode: Talk // The kind of chat it came from.
  due: number // The day it comes back. Days are whole numbers, by the learner's own calendar.
  recalled: number // How many times they got it right on a later day.
}

export type Progress = { phrases: Phrase[]; streak: number; lastDay: number }

type Memory = Progress & {
  signedIn?: boolean // It belongs to an account.
  unsaved?: boolean // The account does not have the last change yet.
}

const KEY = 'uchaarit-memory'
const EMPTY: Progress = { phrases: [], streak: 0, lastDay: 0 }
const DAYS_UNTIL_NEXT = [3, 7] // After it is right once, then twice. After the third time it is learned.
const MOST_PHRASES = 20
const LONGEST = 100 // Letters. The server takes no longer phrase, see server/bring_back.py.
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

function store(memory: Memory) {
  try {
    localStorage.setItem(KEY, JSON.stringify(memory))
  } catch {
    // The browser is full or does not allow it. The chat works without it.
  }
}

let changed = () => {}

/** Calls this after each change that an account should have. */
export function onChange(listener: () => void) {
  changed = listener
}

function save(changes: Partial<Progress>) {
  const memory = { ...load(), ...changes }
  store(memory.signedIn ? { ...memory, unsaved: true } : memory)
  if (memory.signedIn) changed()
}

export function forget() {
  if (load().signedIn) save(EMPTY)
  else localStorage.removeItem(KEY)
}

export function progress(): Progress {
  const { phrases, streak, lastDay } = load()
  return { phrases, streak, lastDay }
}

export function unsaved(): boolean {
  return load().unsaved ?? false
}

/** The account now has this progress. If more has changed since it was sent, that still needs saving. */
export function saved(sent: Progress) {
  if (JSON.stringify(sent) === JSON.stringify(progress())) store({ ...load(), unsaved: false })
}

/** Match the account, or no account. What a visitor did before signing in is added to the account. */
export function sync(account: { progress: Progress | null } | null) {
  const { signedIn, unsaved } = load()
  if (!account) {
    if (signedIn) localStorage.removeItem(KEY) // Someone else may use this browser next.
    return
  }
  const kept = account.progress ?? EMPTY
  if (signedIn && !unsaved) store({ ...kept, signedIn: true })
  else store({ ...join(progress(), kept), signedIn: true, unsaved: true })
}

function join(a: Progress, b: Progress): Progress {
  const lastDay = Math.max(a.lastDay, b.lastDay)
  const alive = [a, b].filter((p) => lastDay - p.lastDay <= COVERED).map((p) => p.streak)
  // The same phrase can be in both. Keep the one that is further along.
  const phrases = [
    ...b.phrases.filter((p) => !a.phrases.some((q) => same(p, q) && q.recalled >= p.recalled)),
    ...a.phrases.filter((p) => !b.phrases.some((q) => same(p, q) && q.recalled > p.recalled)),
  ]
  return { phrases: phrases.slice(-MOST_PHRASES), streak: Math.max(...alive), lastDay }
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

/** Keep a mistake for tomorrow, or a more natural way to say something. A fuller way to say a short answer does not
 *  come back. */
export function remember(fix: Pick<Fix, 'better' | 'aloud'> & Partial<Fix>, mode: Talk, days = 1) {
  const { better, aloud } = fix
  const said = fix.said || fix.instead_of
  if (!said || Math.max(said.length, better.length) > LONGEST) return
  const phrase = { said, better, aloud, mode, due: today() + days, recalled: 0 }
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
