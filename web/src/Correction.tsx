import { inSentence, nearby } from './sentences'

/** A mistake crossed out and put right, inside the learner's own sentence. */
export function Correction({ said, better, aloud = '' }: { said: string; better: string; aloud?: string }) {
  const [before, right, after] = inSentence(better, aloud) ?? ['', better, '']
  const [first, last] = nearby(before, after)
  return (
    <>
      {first}
      <s>{said}</s> <mark>{right}</mark>
      {last}
    </>
  )
}
