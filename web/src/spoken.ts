/** What the other features (beta) ask the server for. See server/extras.py. Each throws a message for the learner. */

export type Tone = 'plain' | 'formal' | 'friendly' | 'short'
export type Spoken = { said: string; better: string }

export const writeMessage = (sound: Blob): Promise<Spoken> => ask('/extras/message', { body: sound })

export const inTone = (text: string, tone: Tone): Promise<{ better: string }> =>
  ask('/extras/tone', { headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text, tone }) })

/** Only after they agreed that their voice may be copied. The audio is an MP3 in base64. */
export const sayFluently = (sound: Blob): Promise<Spoken & { audio: string }> => ask('/extras/fluent?agreed=true', { body: sound })

async function ask<T>(address: string, options: RequestInit): Promise<T> {
  const answer = await fetch(address, { method: 'POST', ...options }).catch(() => null)
  if (answer?.ok) return answer.json()
  const detail = (await answer?.json().catch(() => null))?.detail
  throw new Error(typeof detail === 'string' ? detail : 'The connection was lost. Please try again.')
}
