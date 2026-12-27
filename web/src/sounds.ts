import { useEffect, useState } from 'react'
import { settings } from './settings.ts'

/** Practising pronunciation: the sentences, the coach's voice and the check. See server/pronunciation.py. */

export type Sentence = { text: string; targets: number[] } // The places of the words it is about. Empty if it is about all of them.
export type SoundSet = { id: string; name: string; tip: string; sentences: Sentence[] }
export type Checked = {
  heard: boolean
  word: number | null // The place of the one word to work on.
  swap: { wanted: string; heard: string; tip: string } | null // Such as S and SH. Without it, that word was not heard at all.
}

/** Empty when this website does not offer it. */
export async function soundSets(): Promise<SoundSet[]> {
  const answer = await fetch('/pronunciation')
  if (!answer.ok) throw new Error(`pronunciation: ${answer.status}`)
  return answer.json()
}

let asked: Promise<SoundSet[]> | null = null // They stay the same, so once is enough.

/** Empty until they are here. */
export function useSoundSets(): SoundSet[] {
  const [sets, setSets] = useState<SoundSet[]>([])
  useEffect(() => {
    let gone = false
    asked ??= soundSets().catch((error) => {
      console.warn(error)
      asked = null
      return []
    })
    void asked.then((found) => gone || setSets(found))
    return () => {
      gone = true
    }
  }, [])
  return sets
}

/** Their own words or sentences as a set. This and the next two throw a message for the learner. */
export async function ownSet(texts: string[]): Promise<SoundSet> {
  const headers = { 'Content-Type': 'application/json' }
  const answer = await ask('/pronunciation/own', { method: 'POST', headers, body: JSON.stringify({ texts }) })
  return answer.json()
}

export async function voiceOf(set: string, sentence: number, word?: number): Promise<ArrayBuffer> {
  const asked = new URLSearchParams({ speed: settings().speed })
  if (word !== undefined) asked.set('word', String(word))
  const answer = await ask(`/pronunciation/${set}/${sentence}/voice?${asked}`)
  return answer.arrayBuffer()
}

export async function check(set: string, sentence: number, sound: Blob): Promise<Checked> {
  const answer = await ask(`/pronunciation/${set}/${sentence}`, { method: 'POST', body: sound })
  return answer.json()
}

async function ask(address: string, options?: RequestInit): Promise<Response> {
  const answer = await fetch(address, options).catch(() => null)
  if (answer?.ok) return answer
  const detail = answer && [404, 422, 503].includes(answer.status) ? (await answer.json().catch(() => null))?.detail : null
  throw new Error(typeof detail === 'string' ? detail : 'The connection was lost. Please try again.')
}

/** Without its full stop or comma. */
export const bare = (word: string) => word.replace(/[^\w']/g, '')

/** The sentence, with the word to work on and the words it is about marked. */
export function wordsOf({ text, targets }: Sentence, unclear: number | null) {
  return text.split(' ').map((word, place) => ({ word, target: targets.includes(place), unclear: place === unclear }))
}
