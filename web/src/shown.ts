/** What came across in an interview about a resume. server/deep_interview.py decides it, and keeps only what their own words
 *  prove. */

export type Level = 'clear' | 'partly' | 'missing'
export type Finding = { name: string; level: Level; quote: string; add: string }
export type Section = { title: string; findings: Finding[] }

export const SHOWN: Record<string, string> = {
  own_part: 'What you did yourself',
  reasons: 'Why you chose that way',
  problem: 'A problem, and how you handled it',
  result: 'How it turned out',
  steps: 'What you would do, step by step',
}

export const LEVELS: Record<Level, string> = {
  clear: 'Clear',
  partly: 'Needs more detail',
  missing: 'We did not hear it',
}
