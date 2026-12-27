import type { Topic } from './reports'

/** What kind of mistake a fix in the chat is about. The report asks Sarvam. Here, code only names the plain cases,
 *  and says nothing about the rest. */

const ARTICLES = new Set(['a', 'an', 'the'])
const SMALL = new Set(['in', 'on', 'at', 'to', 'for', 'from', 'of', 'with', 'by', 'since', 'about', 'into'])
const PEOPLE = new Set(['i', 'you', 'he', 'she', 'it', 'we', 'they'])
const HELPERS = new Set(['am', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'get', 'got'])
const PAST: Record<string, string> = {
  go: 'went', come: 'came', see: 'saw', do: 'did', have: 'had', eat: 'ate', take: 'took', give: 'gave', get: 'got', make: 'made',
  say: 'said', tell: 'told', buy: 'bought', think: 'thought', meet: 'met', speak: 'spoke', write: 'wrote', leave: 'left', find: 'found',
}

const wordsOf = (text: string) => text.toLowerCase().replace(/[^a-z' ]/g, '').split(' ').filter(Boolean)

export function kindOfFix(said: string, better: string): Topic | null {
  let before = wordsOf(said)
  let after = wordsOf(better)
  let previous = ''
  while (before.length && before[0] === after[0]) {
    previous = before[0]
    before = before.slice(1)
    after = after.slice(1)
  }
  while (before.length && after.length && before.at(-1) === after.at(-1)) {
    before = before.slice(0, -1)
    after = after.slice(0, -1)
  }
  const changed = [...before, ...after]
  if (!changed.length) return null
  if (changed.every((word) => ARTICLES.has(word))) return 'articles'
  if (changed.every((word) => SMALL.has(word))) return 'prepositions'
  if (!after.length && before.length === 1 && ['have', 'has'].includes(before[0])) return 'past' // I have went, I went.
  if (before.length !== 1 || after.length !== 1) return null
  const [[from], [to]] = [before, after]
  if (HELPERS.has(previous)) return null
  if (PAST[from] === to || to === `${from}ed` || (from.endsWith('e') && to === `${from}d`)) return 'past'
  const withS = (word: string) => [`${word}s`, `${word}es`]
  if (PEOPLE.has(previous) && (withS(from).includes(to) || withS(to).includes(from))) return 'agreement'
  return null
}
