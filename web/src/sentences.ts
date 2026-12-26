/** A correction is only a few words, such as "on the good things". These decide if it makes sense, and show it in the
 *  learner's own sentence. */

const words = (text: string): string[] => text.toLowerCase().match(/[\p{L}\p{N}'’]+/gu) ?? []
const set = (text: string) => new Set(text.split(' '))

const SHORTEST = 3
const LONGEST = 14 // The coach says no longer sentence, see LONGEST_SPOKEN in server/fixes.py.
const SUBJECTS = set('i he she we they you it there')
const NOUN_STARTS = set('a an the my our your his her their this that these those every all some many most one')
const VERBS = set(
  "is are was were isn't aren't wasn't weren't has have had hasn't haven't do does did don't doesn't didn't can can't could couldn't " +
    "will won't would should must goes went likes liked wants wanted works worked lives lived makes made takes took gives gave gets got " +
    'comes came says said knows helps helped needs plays played teaches taught looks feels studies studied',
)
const OPENERS = set('in on at after before during since for last next yesterday today tomorrow now sometimes usually every actually also this from with')
const LINKS = set('who which that where when while if what how why whom whose as than or') // "The place where I live" is not a sentence.
const LOOSE_ENDS = set('a an the my our your his her their to of and or but because is am are was were very with for at from into')

/** Does it make sense alone? It goes by simple signs, and a sentence that it misses only means one phrase less to practise. */
export function isSentence(text: string): boolean {
  const all = words(text)
  if (all.length < SHORTEST || all.length > LONGEST || LOOSE_ENDS.has(all[all.length - 1])) return false
  const subject = all.findIndex((word) => SUBJECTS.has(word.replace(/['’].*/, '')))
  if (subject === 0) return true
  const verb = all.findIndex((word) => VERBS.has(word))
  if (NOUN_STARTS.has(all[0]) && verb > 1 && (subject < 0 || verb < subject)) return !all.slice(1, verb).some((word) => LINKS.has(word))
  return subject > 0 && all.length - subject > 2 && OPENERS.has(all[0]) && !all.slice(0, subject).some((word) => LINKS.has(word))
}

/** What comes before and after these words in the sentence. Undefined if they are not in it. */
export function inSentence(better: string, sentence: string): [string, string] | undefined {
  const at = ` ${sentence} `.indexOf(` ${better} `)
  return at < 0 ? undefined : [sentence.slice(0, at), sentence.slice(at + better.length)]
}

const AROUND = 6 // Words on each side. More would hide the correction.

/** The nearest words of a long sentence. */
export function nearby([before, after]: [string, string]): [string, string] {
  const [first, last] = [before.trim().split(/\s+/), after.trim().split(/\s+/)]
  return [
    first.length > AROUND ? `... ${first.slice(-AROUND).join(' ')} ` : before,
    last.length > AROUND ? ` ${last.slice(0, AROUND).join(' ')} ...` : after,
  ]
}
