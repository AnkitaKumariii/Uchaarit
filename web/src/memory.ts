import { isSentence } from './sentences.ts'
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

export type Progress = {
  phrases: Phrase[]
  streak: number
  lastDay: number
  days: number[] // The latest ones they talked on, for the dots of the week. Older memories don't have them.
}

export type SavedProgress = Omit<Progress, 'days'> & Partial<Pick<Progress, 'days'>> // Accounts from before the dots have no days.

type Memory = Progress & {
  signedIn?: boolean // It belongs to an account.
  unsaved?: boolean // The account does not have the last change yet.
}

const KEY = 'uchaarit-memory'
const EMPTY: Progress = { phrases: [], streak: 0, lastDay: 0, days: [] }
const DAYS_UNTIL_NEXT = [3, 7] // After it is right once, then twice. After the third time it is learned.
const MOST_PHRASES = 20
const LONGEST = 100 // Letters. The server takes no longer phrase, see server/bring_back.py.
const WEEK = 7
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
  const { phrases, streak, lastDay, days } = load()
  return { phrases, streak, lastDay, days }
}

export function unsaved(): boolean {
  return load().unsaved ?? false
}

/** The account now has this progress. If more has changed since it was sent, that still needs saving. */
export function saved(sent: Progress) {
  if (JSON.stringify(sent) === JSON.stringify(progress())) store({ ...load(), unsaved: false })
}

/** Match the account, or no account. What a visitor did before signing in is added to the account. */
export function sync(account: { progress: SavedProgress | null } | null) {
  const { signedIn, unsaved } = load()
  if (!account) {
    if (signedIn) localStorage.removeItem(KEY) // Someone else may use this browser next.
    return
  }
  const kept = { ...EMPTY, ...account.progress }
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
  return { phrases: fit(phrases), streak: Math.max(...alive), lastDay, days: latest([...a.days, ...b.days]) }
}

/** Each day once, and only those that week() can need: seven, and the one before them. */
const latest = (days: number[]) => [...new Set(days)].sort((a, b) => a - b).slice(-WEEK - 1)

/** Have they never answered here, or asked to be forgotten? */
export function isNew(): boolean {
  return load().lastDay === 0
}

/** The phrase that comes back first. Never a few words that make no sense alone, which older memories can still have. */
export function next(): Phrase | undefined {
  const now = today()
  return load()
    .phrases.filter((p) => isSentence(p.aloud))
    .reduce<Phrase | undefined>((first, p) => (first && before(first, p, now) ? first : p), undefined)
}

/** Does a come back before b, which is newer? A chat asks about one phrase, so of those whose day has come, it is the one
 *  closest to learned. Otherwise each day's new mistakes would push out the older ones, and none would ever be learned. */
function before(a: Phrase, b: Phrase, now: number): boolean {
  if (a.due <= now && b.due <= now) return a.recalled > b.recalled
  return a.due < b.due
}

/** When there are too many, the oldest of those they are furthest from learning make room. */
function fit(phrases: Phrase[]): Phrase[] {
  const extra = phrases.length - MOST_PHRASES
  if (extra <= 0) return phrases
  const dropped = new Set([...phrases].sort((a, b) => a.recalled - b.recalled).slice(0, extra)) // Sorting keeps the order of equals.
  return phrases.filter((p) => !dropped.has(p))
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
 *  come back, and nor do a few words that make no sense alone. */
export function remember(fix: Pick<Fix, 'better' | 'aloud'> & Partial<Fix>, mode: Talk, days = 1) {
  const { better, aloud } = fix
  const said = fix.said || fix.instead_of
  if (!said || Math.max(said.length, better.length) > LONGEST || !isSentence(aloud)) return
  const phrase = { said, better, aloud, mode, due: today() + days, recalled: 0 }
  save({ phrases: fit([...load().phrases.filter((p) => !same(p, phrase)), phrase]) })
}

/** One spoken answer keeps the streak. If a phrase was due, it has now had its turn and waits until tomorrow. It also goes
 *  a step back, so that one they keep getting wrong lets others have a turn. recalled() undoes that if they were right. */
export function answered(phrase?: Phrase) {
  const { phrases, streak, lastDay, days } = load()
  const day = today()
  save({
    streak: day === lastDay ? streak : day - lastDay <= COVERED ? streak + 1 : 1,
    lastDay: day,
    days: latest([...days, day]),
    phrases: phrases.map((p) => (phrase && same(p, phrase) && p.due <= day ? { ...p, due: day + 1, recalled: Math.max(0, p.recalled - 1) } : p)),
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

export type Day = { day: number; is: 'done' | 'covered' | 'missed' | 'open' } // Open is today, before they talk.

/** The last seven days, today last. Undefined while an older memory knows the streak but not its days. */
export function week(): Day[] | undefined {
  const { days } = load()
  const now = today()
  const shown = Array.from({ length: WEEK }, (_, i) => now - WEEK + 1 + i)
  const fewest = Math.min(streak().days, 3) // A streak has at least this many in a week, even with covered days.
  if (shown.filter((day) => days.includes(day)).length < fewest) return undefined
  return shown.map((day) => {
    if (days.includes(day)) return { day, is: 'done' }
    if (day === now) return { day, is: 'open' }
    const covered = days.includes(day - 1) && (days.includes(day + 1) || day + 1 === now)
    return { day, is: covered ? 'covered' : 'missed' }
  })
}
