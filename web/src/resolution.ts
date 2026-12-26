/** The New Year challenge: one 45-second talk a day. The server counts the days, see server/new_year.py. */

export type Offer = {
  open: boolean // They can still join or start again.
  length: number
  misses: number
  starts: string // Like 2027-01-01.
  starts_in: number // Days.
  last_start: string
}

export type Run = {
  state: 'on' | 'over' | 'finished'
  days: number
  today: boolean // Today counts already.
  can_miss: number // Days, from now on.
  starts_in: number
  first: string | null
  last: string | null
  shoutout: string | null // The name we may post.
}

export function dateOf(day: string, year = false): string {
  const options: Intl.DateTimeFormatOptions = { day: 'numeric', month: 'long', timeZone: 'UTC' }
  return new Date(day).toLocaleDateString('en-GB', year ? { ...options, year: 'numeric' } : options)
}

export const count = (days: number) => `${days} ${days === 1 ? 'day' : 'days'}`

/** What to say with the report of a talk, for someone who has joined. Before it starts, nothing. */
export function afterTalk(run: Run, { length }: Offer): string {
  if (run.state === 'over' || run.starts_in > 0) return ''
  if (run.state === 'finished') return 'You finished the New Year challenge! Your certificate is on the start page.'
  if (!run.today) return "Today doesn't count for your New Year challenge yet. Speak for the full 45 seconds."
  return `Today counts for your New Year challenge. ${run.days} of ${count(length)} done.`
}
