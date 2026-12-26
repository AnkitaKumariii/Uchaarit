import { inSentence, nearby } from './sentences'

/** A mistake crossed out and put right, inside the learner's own sentence. */
export function Correction({ said, better, aloud = '' }: { said: string; better: string; aloud?: string }) {
  const [before, after] = nearby(inSentence(better, aloud) ?? ['', ''])
  return (
    <>
      {before}
      <s>{said}</s> <mark>{better}</mark>
      {after}
    </>
  )
}
