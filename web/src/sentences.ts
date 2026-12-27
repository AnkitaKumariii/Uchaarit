/** A correction is only a few words, such as "on the good things". These show it in the learner's own sentence. */

/** Has the server checked that it is a good whole sentence? Those end with a full stop. Older phrases and reports have
 *  none, and can be broken English, so they are not shown. See _good_sentences in server/coach.py. */
export function isSentence(text = ''): boolean {
  return /\S\s+\S.*[.?!]$/.test(text)
}

/** What comes before the words, the words as they are in the sentence, and what comes after. Undefined if it is not a good
 *  sentence, or they are not in it. */
export function inSentence(better: string, sentence: string): [string, string, string] | undefined {
  const words = better.match(/[\p{L}\p{N}'’]+/gu)
  if (!words || !isSentence(sentence)) return undefined
  const found = new RegExp(`(^|[^\\p{L}\\p{N}'’])(${words.join('[^\\p{L}\\p{N}]+')})(?![\\p{L}\\p{N}'’])`, 'iu').exec(sentence)
  if (!found) return undefined
  const at = found.index + found[1].length
  return [sentence.slice(0, at), found[2], sentence.slice(at + found[2].length)]
}

const AROUND = 6 // Words on each side. More would hide the correction.

/** The nearest words of a long sentence. */
export function nearby(before: string, after: string): [string, string] {
  const [first, last] = [before.trim().split(/\s+/), after.trim().split(/\s+/)]
  return [
    first.length > AROUND ? `... ${first.slice(-AROUND).join(' ')} ` : before,
    last.length > AROUND ? ` ${last.slice(0, AROUND).join(' ')} ...` : after,
  ]
}
