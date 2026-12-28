import type { Mood } from './character'
import type { Answer, View } from './useConversation'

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
