import type { Mood } from './character'
import type { Answer, View } from './useConversation'

export const PAUSE = 700 // Milliseconds. Shorter silences are part of talking.

/** What the mascot shows in a chat. It is never sad about a mistake, and never laughs at one. */

/** What it shows for as long as this part of the chat lasts. `voice`: they have just been heard. */
export function feelingIn(view: View, voice: boolean): Mood {
  switch (view.turn) {
    case 'connecting':
      return 'greeting'
    case 'thinking':
    case 'reporting':
      return 'thinking'
    case 'speaking':
      return view.name ? 'listening' : 'speaking' // With a name, it is not the coach who talks.
    case 'listening':
      if (view.notice) return 'worried' // About the connection, and not about them.
      if (view.faint) return 'straining'
      if (view.finishing) return 'thinking'
      if (view.comparing) return 'listening'
      return voice ? 'listening' : view.you ? 'calm' : 'curious'
  }
}

export type Reaction = 'laughing' | 'encouraging' | 'pleased' | 'pointing'

/** What it shows for a moment when there is something new about their last answer. */
export function reactionTo({ fix, doubt, perhaps, advice, second, fixed, selfFixed, recalled }: Answer): Reaction | null {
  if (second) return fixed ? 'laughing' : fixed === false ? 'encouraging' : null
  if (selfFixed !== undefined) return selfFixed ? 'laughing' : 'encouraging'
  if (recalled) return 'laughing'
  if (fix || advice || perhaps) return 'pointing'
  // Only a small smile. Good English can also be about something sad.
  return fix === null && !doubt ? 'pleased' : null
}

export type Seated = { mood: Mood; speaks: boolean; looksAt: number | null } // looksAt: a seat, or null for ahead.

/** What each one at a table shows. The learner has the last seat. `voice`: the learner has just been heard. */
export function feelingsAt(view: View, names: readonly string[], voice: boolean): Seated[] {
  const you = names.length
  const seats = [...names, 'You'].map((_, seat) => seat)
  if (view.turn === 'connecting') return seats.map(() => ({ mood: 'greeting', speaks: false, looksAt: null }))
  const talking =
    view.turn === 'listening' ? (voice || view.you ? you : null) : view.turn !== 'speaking' ? null : view.name ? names.indexOf(view.name) : you === 1 ? 0 : null
  return seats.map((seat) => {
    if (seat === talking) return { mood: 'speaking', speaks: true, looksAt: null }
    const looksAt = talking ?? (view.turn === 'listening' && seat !== you ? you : null)
    if (view.turn === 'thinking') return { mood: seat === you ? 'calm' : 'thinking', speaks: false, looksAt: null }
    if (view.turn === 'listening' && view.notice) return { mood: 'worried', speaks: false, looksAt } // About the connection.
    if (view.turn === 'listening' && view.faint && seat !== you) return { mood: 'straining', speaks: false, looksAt }
    return { mood: talking === null ? 'calm' : 'listening', speaks: false, looksAt }
  })
}
