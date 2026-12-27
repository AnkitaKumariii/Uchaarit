/** What learners choose about the coach. The names are the server's, in server/level.py and server/config.py. */

export const LEVELS = {
  beginner: { name: 'Beginner', about: 'Easy words. The coach corrects the bigger mistakes and helps you fix them.' },
  intermediate: { name: 'Intermediate', about: 'Everyday words. The coach asks you to fix a mistake yourself first.' },
  advanced: { name: 'Advanced', about: 'Richer words and harder questions. You also hear more natural ways to say things.' },
}
export const SPEEDS = { slow: { name: 'Slow' }, normal: { name: 'Normal' }, fast: { name: 'Fast' } }

/** Checking the pronunciation in a chat. Only some copies of this website can. See server/listen_closely.py. */
export const SOUNDS = { off: { name: 'Off' }, on: { name: 'On' } }

export type Settings = { level: keyof typeof LEVELS; speed: keyof typeof SPEEDS; sounds: keyof typeof SOUNDS }

const KEY = 'uchaarit-settings'
const USUAL: Settings = { level: 'intermediate', speed: 'normal', sounds: 'off' }

const followers = new Set<(now: Settings) => void>()
let chosen: Settings | null = null // For when the browser keeps nothing.

export function settings(): Settings {
  return (chosen ??= read())
}

export function keep(changes: Partial<Settings>): Settings {
  chosen = { ...settings(), ...changes }
  try {
    localStorage.setItem(KEY, JSON.stringify(chosen))
  } catch {
    // It still counts until the page is closed.
  }
  for (const follower of followers) follower(chosen)
  return chosen
}

/** Hear about each change, until you call what this returns. */
export function follow(follower: (now: Settings) => void): () => void {
  followers.add(follower)
  return () => void followers.delete(follower)
}

export function read(): Settings {
  try {
    const { level, speed, sounds } = JSON.parse(localStorage.getItem(KEY) ?? '{}')
    return {
      level: Object.hasOwn(LEVELS, level) ? level : USUAL.level,
      speed: Object.hasOwn(SPEEDS, speed) ? speed : USUAL.speed,
      sounds: Object.hasOwn(SOUNDS, sounds) ? sounds : USUAL.sounds,
    }
  } catch {
    return USUAL
  }
}
