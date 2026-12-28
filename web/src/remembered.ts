import type { Offer, Run } from './resolution'

/** What the New Year strip showed last, so that it is there at once after a refresh. The server's answer then replaces it. */

export type Strip = { offer: Offer; run: Run | null }

const KEY = 'uchaarit-new-year'
const DAY = 86_400_000
const INDIA = 5.5 * 3_600_000 // The server counts days in Indian time.
const BEGINS = '2027-01-01'

const today = () => Math.floor((Date.now() + INDIA) / DAY)
const numberOf = (day: string) => Date.parse(day) / DAY
const dateOf = (day: number) => new Date(day * DAY).toISOString().slice(0, 10)

/** For a first visit. The numbers are the ones in server/new_year.py. */
function usual(): Strip {
  return { run: null, offer: onDay(today(), { open: true, length: 21, misses: 3, starts: BEGINS, starts_in: 0, last_start: '2027-01-31' }) }
}

function onDay(day: number, offer: Offer): Offer {
  const starts = Math.max(day, numberOf(BEGINS))
  return { ...offer, open: day <= numberOf(offer.last_start), starts: dateOf(starts), starts_in: starts - day }
}

/** The same challenge some days later, without a talk since. */
function later(run: Run, days: number): Run {
  if (days <= 0 || run.state !== 'on') return run
  const missed = Math.max(0, days - run.starts_in) - (run.today ? 1 : 0)
  const can_miss = run.can_miss - Math.max(0, missed)
  return {
    ...run,
    state: can_miss < 0 ? 'over' : 'on',
    today: false,
    can_miss: Math.max(0, can_miss),
    starts_in: Math.max(0, run.starts_in - days),
  }
}

/** Null if there was no challenge to show, because registration is off. */
export function recall(): Strip | null {
  try {
    const kept: { day: number; strip: Strip | null } | null = JSON.parse(localStorage.getItem(KEY) ?? 'null')
    if (!kept) return usual()
    if (!kept.strip) return null
    const { offer, run } = kept.strip
    return { offer: onDay(today(), offer), run: run && later(run, today() - kept.day) }
  } catch {
    return usual()
  }
}

export function keep(strip: Strip | null) {
  // Not the name for the shoutout, which the strip does not show.
  const shown = strip && { ...strip, run: strip.run && { ...strip.run, shoutout: null } }
  try {
    localStorage.setItem(KEY, JSON.stringify({ day: today(), strip: shown }))
  } catch {
    // The browser is full or does not allow it. The strip then starts as it does on a first visit.
  }
}
