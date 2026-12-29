import type { Situation } from './useConversation'

/** What the left panel opens. Home starts one easy question, and 'modes' shows everything on one page. */
export type Place = 'home' | 'modes' | 'everyday' | 'interview' | Situation | 'challenge' | 'sounds' | 'extras' | 'progress' | 'sign-in'
