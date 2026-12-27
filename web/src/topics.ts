import { isAdult } from './age'
import { nextCard } from './deck'
import type { ChallengeTake } from './reports'
import { ROLES } from './roles'

/** The 45-second challenge: what they can choose, and where the topics come from. See server/topics.py. */

export const SECONDS = 45

export type Topic = {
  id: string
  area: string
  level: string
  text: string
  points: string[] // Things to say, or questions to answer when the topic is about an area they typed.
  words: string[] // Some have a meaning, after a colon.
}

export type Part = 'point' | 'reason' | 'example' | 'ending'

export const PARTS: { part: Part; short: string; name: string; tip: string }[] = [
  { part: 'point', short: 'Point', name: 'A clear point', tip: 'Say what you think in your first sentence.' },
  { part: 'reason', short: 'Reason', name: 'A reason', tip: 'Use "because" to say why.' },
  { part: 'example', short: 'Example', name: 'An example', tip: 'Give one real example.' },
  { part: 'ending', short: 'Ending', name: 'An ending', tip: 'Finish with "So that is why..."' },
]

/** The parts a take had, as one sentence. */
export function partsOf({ parts, seconds }: ChallengeTake): string {
  const names = PARTS.filter(({ part }) => parts?.includes(part)).map(({ name }) => name.toLowerCase())
  if (!names.length) return `You spoke for ${seconds} seconds.`
  const last = names.pop()
  return `You had ${names.length ? `${names.join(', ')} and ${last}` : last}.`
}

export const AREAS: { area: string; name: string }[] = [
  { area: 'general', name: 'Everyday topics' },
  ...ROLES.filter(({ role }) => role !== 'any').map(({ role, name }) => ({ area: role, name })),
]

export const LEVELS = ['easy', 'medium', 'hard'] as const
export type Level = (typeof LEVELS)[number]
export type Choice = { area: string; level: Level } // An area from the list, or one they typed.

const KEY = 'uchaarit-challenge'

export function lastChoice(): Choice {
  try {
    const { area, level } = JSON.parse(localStorage.getItem(KEY) ?? '{}')
    if (typeof area === 'string' && LEVELS.includes(level)) return { area, level }
  } catch {
    // Start from the beginning.
  }
  return { area: 'general', level: 'easy' }
}

export async function topicOfTheDay(): Promise<Topic> {
  const answer = await fetch('/topics/today')
  if (!answer.ok) throw new Error(`topic of the day: ${answer.status}`)
  return answer.json()
}

/** A new topic. It throws a message for the learner if there is none. */
export async function findTopic(choice: Choice, besides = ''): Promise<Topic> {
  try {
    localStorage.setItem(KEY, JSON.stringify(choice))
  } catch {
    // They choose again next time.
  }
  const listed = AREAS.some(({ area }) => area === choice.area)
  const answer = await fetch('/topics', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ ...choice, besides, adult: isAdult(), deck: listed ? nextCard(`-${choice.area}-${choice.level}`) : '' }),
  }).catch(() => null)
  if (answer?.ok) return answer.json()
  const detail = answer?.status === 422 ? (await answer.json()).detail : null
  throw new Error(typeof detail === 'string' ? detail : 'We could not find a topic. Please try again.')
}
