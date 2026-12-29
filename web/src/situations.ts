import type { Situation } from './useConversation'

/** Situations to practise in, with other people. server/scene.py runs them. */

export type Help = { title: string; lines: readonly string[] } // Stays on screen while it is their turn.

type About = {
  name: string
  short: string
  people: readonly string[] // The project has one listener, whom they choose.
  who: string // Who is there, and what happens.
  help: Help
}

export const SITUATIONS: Record<Situation, About> = {
  standup: {
    name: 'Daily standup',
    short: 'Give your update to a small team',
    people: ['Neha', 'Rohan'],
    who: 'Neha leads a short team meeting. Rohan gives his update first, then you give yours. They will ask you about it.',
    help: {
      title: 'A good update says',
      lines: ['what you finished', 'what you are doing next', 'what is in your way'],
    },
  },
  discussion: {
    name: 'Group discussion',
    short: 'Share your view, and cut in politely',
    people: ['Dev', 'Rohan', 'Ishita'],
    who: 'Dev gives a topic to you, Rohan and Ishita. They talk to you and to each other, and they go on without you if you stay silent. You can cut in at any time.',
    help: {
      title: 'Ways to come in',
      lines: ['I see your point, but...', "I'd like to add something.", 'Can I give an example?'],
    },
  },
  project: {
    name: 'Explain a project',
    short: 'To a newcomer, an expert or a busy manager',
    people: [],
    who: 'Pick anything you made or did, at college, at work or at home. Your listener asks questions, tells you what they understood, and then you explain it once more in thirty seconds.',
    help: {
      title: 'Cover these',
      lines: ['who it is for', 'what you did yourself', 'how it works', 'how it turned out'],
    },
  },
}

export const INTERVIEWER = ['Interviewer'] as const // For a mock interview.

// The server has the same list, in server/scene.py.
export const LISTENERS = [
  { listener: 'newcomer', name: 'Ishita, who knows nothing about your field' },
  { listener: 'expert', name: 'Dev, an expert in your field' },
  { listener: 'manager', name: 'Neha, a manager with little time' },
] as const

/** Everyone but the learner. */
export function othersIn(mode: string, listener?: Listener): readonly string[] {
  if (!(mode in SITUATIONS)) return []
  const chosen = LISTENERS.filter((one) => one.listener === listener).map(({ name }) => name.split(',')[0])
  return chosen.length ? chosen : SITUATIONS[mode as Situation].people
}

export type Listener = (typeof LISTENERS)[number]['listener']

/** For a standup without a job. Each has what is finished, what is next and what is in the way. */
const DAYS = [
  ['You finished the sign-up page of a food app.', 'Today you test it.', 'You are waiting for the final colours.'],
  ['You called ten old customers.', 'Today you write a report about them.', 'Three of them did not answer.'],
  ['You planned the college fest budget.', 'Today you meet the sound team.', 'Their price is too high.'],
  ['You cleaned up last month\'s sales sheet.', 'Today you make two charts from it.', 'Some numbers are missing.'],
  ['You wrote the first page of a user guide.', 'Today you write the second.', 'You need someone to check it.'],
  ['You trained two new people at the help desk.', 'Today they take their first calls.', 'One headset is broken.'],
  ['You designed a poster for a health camp.', 'Today you send it to the printer.', 'You do not have the final date yet.'],
  ['You counted the stock in the shop.', 'Today you order what is missing.', 'The supplier is closed until noon.'],
]

export function aDay(): Help {
  return { title: 'Your day', lines: DAYS[Math.floor(Math.random() * DAYS.length)] }
}

/** What a good one has, as the report names it, both when it was there and when it was missing. The server decides which of them were there. */
export const PARTS: Record<string, string> = {
  finished: 'What you finished',
  next: 'What you are doing next',
  in_the_way: 'What is in your way',
  started: 'Speaking first',
  side: 'A clear opinion',
  reason: 'A reason or an example',
  answered: "An answer to someone else's point",
  summed_up: 'A summary of what the others said',
  purpose: 'Who it is for, or why you did it',
  own_part: 'What you did yourself',
  how: 'How it works, or how you did it',
  result: 'How it turned out',
}
