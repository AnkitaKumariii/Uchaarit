import { isSentence } from './sentences.ts'
import type { Section } from './shown'
import { SITUATIONS } from './situations.ts'
import type { Part } from './topics'
import type { Mode } from './useConversation'

/** What a report holds, and how one learner's reports compare with each other. Never with anyone else's.
 *  server/chat_report.py writes them. */

export type Topic = 'past' | 'agreement' | 'articles' | 'prepositions' | 'plurals' | 'verbs' | 'words'

export type Speech = { words: number; stretches: number; long_pauses: number; fillers: number }

export type Mistake = {
  said: string
  better: string
  aloud: string
  why: string
  topic: Topic
  mentioned: boolean // Did the coach talk about it in the chat?
  fixed: boolean
}

export type ChallengeTake = {
  seconds: number
  speech: Speech | null
  parts: Part[] | null // The ones it had. null if it could not be checked.
  covered: number[] | null // Which of the points, counted from 0.
}

export type Report = {
  made: string
  mode: Mode | 'challenge'
  role: string
  answers: number
  speech: Speech | null
  best: {
    kind: 'self_fixed' | 'used_fix' | 'chose_fix' | 'recalled' | 'fewer_pauses'
    said: string
    better: string
    aloud?: string // Older reports don't have it.
    first: number
    second: number
  } | null
  mistakes: Mistake[]
  natural?: { said: string; better: string }[] // More natural ways to say what was already correct.
  stronger: { question: string; said: string; better: string } | null
  advice: { question: string; advice: string }[]
  unchecked?: number // Answers that we could not check, or not put right.
  recalled: string
  unclear?: { word: string; wanted: string; heard: string; clear_later: boolean }[] | null // null if it was not checked.
  challenge: {
    topic: string
    area: string
    points: string[]
    first: ChallengeTake
    second: ChallengeTake | null
    best_sentence: string
  } | null
  situation?: { about: string; parts: { name: string; there: boolean }[] } | null // Practised with other people.
  sections?: Section[] // An interview about a resume.
}

export const TOPICS: Record<Topic, string> = {
  past: 'Talking about the past',
  agreement: 'He goes, they go',
  articles: 'A, an and the',
  prepositions: 'Small words like in, at and for',
  plurals: 'One and many',
  verbs: 'Verb forms',
  words: 'Choice of words',
}

/** The same, short enough for a badge. */
export const BADGES: Record<Topic, string> = {
  past: 'Past tense',
  agreement: 'He goes, they go',
  articles: 'A, an, the',
  prepositions: 'Small words',
  plurals: 'One and many',
  verbs: 'Verb forms',
  words: 'Choice of words',
}

const ENOUGH_WORDS = 40 // With fewer, the numbers of a chat say little.
const USUAL = 5 // The chats before this one that make "your usual".
const GROUP = 3 // The first chats, and the latest ones.

export type Measure = { name: string; of: (speech: Speech) => number }

/** A stretch ends with a long pause or with the answer. */
export const IN_ONE_GO: Measure = { name: 'Words without a long pause', of: (s) => s.words / s.stretches }
export const MEASURES: Measure[] = [
  IN_ONE_GO,
  { name: 'Um and uh per 100 words', of: (s) => (100 * s.fillers) / Math.max(1, s.words) },
]

export function kindOf({ mode, role, challenge }: Report): string {
  if (challenge) return `45 seconds: ${challenge.topic}`
  if (role) return `Interview: ${role}`
  if (mode in SITUATIONS) return SITUATIONS[mode as keyof typeof SITUATIONS].name
  return mode === 'interview' ? 'Job interview' : 'Everyday chat'
}

/** The name for a list that already says if it was a chat or a talk. */
export const titleOf = (report: Report) => report.challenge?.topic ?? kindOf(report)

export type Track = 'chats' | 'talks'

export const on = (reports: Report[], track: Track) => reports.filter((r) => !!r.challenge === (track === 'talks'))

/** Only their chats, or only their 45-second talks: whichever they do more. People speak differently in the two,
 *  so mixing them would show a change that is not there. */
export function alike(reports: Report[]): Report[] {
  return on(reports, mainTrack(reports))
}

export const mainTrack = (reports: Report[]): Track => (on(reports, 'talks').length * 2 > reports.length ? 'talks' : 'chats')

export const dayOf = ({ made }: Report) =>
  new Date(made).toLocaleDateString(undefined, { day: 'numeric', month: 'short' })

export const round = (value: number) => Math.round(value * 10) / 10

export const spoke = (report: Report): report is Report & { speech: Speech } =>
  report.speech !== null && report.speech.words >= ENOUGH_WORDS

/** The middle value of the last few chats, so that one odd chat does not move it. Undefined without any. */
export function usual(earlier: Report[], { of }: Measure): number | undefined {
  const values = earlier.filter(spoke).slice(0, USUAL).map((r) => of(r.speech)).sort((a, b) => a - b)
  if (!values.length) return undefined
  const middle = values.length >> 1
  return values.length % 2 ? values[middle] : (values[middle - 1] + values[middle]) / 2
}

/** The first chats and the latest ones, never the same chat in both. Reports are newest first. */
export function firstAndLatest(reports: Report[]): { first: Report[]; latest: Report[] } | undefined {
  const size = Math.min(GROUP, reports.length >> 1)
  return size ? { first: reports.slice(-size), latest: reports.slice(0, size) } : undefined
}

/** All the speech of some chats together, so that a longer chat counts for more. */
export function together(reports: Report[]): Speech {
  const sum = (key: keyof Speech) => reports.reduce((total, r) => total + (r.speech?.[key] ?? 0), 0)
  return {
    words: sum('words'),
    stretches: sum('stretches'),
    long_pauses: sum('long_pauses'),
    fillers: sum('fillers'),
  }
}

export type Count = { mistakes: number; answers: number }

/** How often each kind of mistake came, in the first chats and the latest. The most common first. */
export function habits(reports: Report[]): { topic: Topic; first: Count; latest: Count }[] {
  const groups = firstAndLatest(reports)
  if (!groups) return []
  const count = (group: Report[], topic: Topic): Count => ({
    mistakes: group.flatMap((r) => r.mistakes).filter((m) => m.topic === topic).length,
    answers: group.reduce((total, r) => total + r.answers, 0),
  })
  return (Object.keys(TOPICS) as Topic[])
    .map((topic) => ({ topic, first: count(groups.first, topic), latest: count(groups.latest, topic) }))
    .filter(({ first, latest }) => first.mistakes + latest.mistakes > 1)
    .sort((a, b) => b.first.mistakes + b.latest.mistakes - a.first.mistakes - a.latest.mistakes)
}

/** Phrases from earlier chats that they got right on a later day. Older reports have only a few words of each, so its
 *  sentence comes from the report of the mistake. Without one, it is left out. */
export function learned(reports: Report[]): string[] {
  const mistakes = reports.flatMap((r) => r.mistakes)
  const sentences = reports
    .filter((r) => r.recalled)
    .map(({ recalled }) => (isSentence(recalled) ? recalled : (mistakes.find((m) => m.better === recalled)?.aloud ?? '')))
  return [...new Set(sentences.filter(isSentence))]
}
