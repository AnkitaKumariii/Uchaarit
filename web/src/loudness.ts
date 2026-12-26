// All loudness here is the root mean square of a short piece of sound, where 1 is the loudest possible.
const REMEMBER = 3000 // Milliseconds. A new steady noise counts as background after about this long.
const STARTS = 2.5 // How many times louder than the background a voice is when it starts.
const GOES_ON = 1.6 // The same for its softer sounds, once it has started.
const FAINTEST = 0.003 // Anything below this is silence, on any microphone.
const FIRST_GUESS = 0.08 // A usual voice, until we have heard this one.
const SOFTEST = 0.02 // A usual voice is never taken to be softer than this, or a rustle would look like a shout.
const GETS_LOUDER = 300 // Milliseconds to follow a louder voice. A slammed door is over sooner.
const GETS_SOFTER = 3000 // Milliseconds to follow a softer voice.
const GAP = 150 // Milliseconds. Gaps inside and between words are shorter than this.

/** Turns loudness into the height of a wave: 0 when nobody speaks, and about 1 for the loud parts of this voice. */
export function voiceHeight(): (loudness: number, time: number) => number {
  let heard: { loudness: number; time: number }[] = []
  let loud = FIRST_GUESS
  let last = 0
  let voiceAt = -Infinity

  return (loudness, time) => {
    const passed = Math.min(100, time - last)
    last = time
    heard = heard.filter((h) => time - h.time < REMEMBER)
    heard.push({ loudness, time })

    // Even a fast speaker leaves gaps, so the quietest tenth is the room and not the voice.
    const background = heard.map((h) => h.loudness).sort((a, b) => a - b)[Math.floor(heard.length / 10)]
    const louder = time - voiceAt < GAP ? GOES_ON : STARTS
    if (loudness < Math.max(FAINTEST, background * louder)) return 0
    voiceAt = time

    const pace = loudness > loud ? GETS_LOUDER : GETS_SOFTER
    loud = Math.max(SOFTEST, loud + (loudness - loud) * (1 - Math.exp(-passed / pace)))
    return Math.min(1, (loudness / loud) ** 0.8 * 0.8)
  }
}

const SETTLE = 250 // Milliseconds for the whole ripple to go flat after such a gap.

/** How much of the ripple to show, from 1 while someone speaks to 0 once they have stopped. */
export function settling(sinceVoice: number): number {
  return Math.min(1, Math.max(0, 1 - (sinceVoice - GAP) / SETTLE))
}
