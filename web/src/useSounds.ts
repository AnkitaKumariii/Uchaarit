import { useCallback, useEffect, useRef, useState } from 'react'
import { type Level, Mic, Speaker } from './audio'
import { answered } from './memory'
import { check, type Checked, type SoundSet, voiceOf } from './sounds'
import { Tape } from './tape'
import { explain } from './useConversation'

export type Stage = 'ready' | 'opening' | 'recording' | 'checking'
export type Voice = 'sentence' | 'word' | 'yours' // What is playing.

const LONGEST = 12 * 10 // The microphone sends ten blocks a second.

type State = {
  place: number // In the queue.
  queue: number[] // The sentences of this round.
  stage: Stage
  playing: Voice | null
  result: Checked | null
  yours: string | null // Their last try, to hear again.
  problem: string
  unclear: Record<number, number> // For each sentence, the word that was still not clear in the last try.
}

type Live = { mic?: Mic; speaker?: Speaker; player?: HTMLAudioElement; blocks: ArrayBuffer[]; tape: Tape; turn: number; first: boolean }

const START = { stage: 'ready', playing: null, result: null, yours: null, problem: '' } as const

/** One set of sentences. For each: hear it, say it, and find out about one word. */
export function useSounds(set: SoundSet) {
  const [state, setState] = useState<State>({ ...START, place: 0, queue: set.sentences.map((_, i) => i), unclear: {} })
  const live = useRef<Live>({ blocks: [], tape: new Tape(), turn: 0, first: true })
  const number = state.queue[state.place]

  const update = useCallback((changes: Partial<State>) => setState((now) => ({ ...now, ...changes })), [])

  /** Stops whatever runs. The number it gives says later whether something newer has begun. */
  const quiet = useCallback(() => {
    const now = live.current
    now.mic?.close()
    now.mic = undefined
    now.speaker?.stop()
    now.player?.pause()
    now.turn += 1
    return now.turn
  }, [])

  useEffect(
    () => () => {
      quiet()
      live.current.speaker?.close()
      live.current.speaker = undefined
      live.current.tape.erase()
    },
    [quiet],
  )

  const hear = useCallback(
    async (word?: number) => {
      const turn = quiet()
      const now = live.current
      now.speaker ??= new Speaker() // After a tap, or the browser keeps it silent.
      update({ playing: word === undefined ? 'sentence' : 'word', problem: '' })
      try {
        const sound = await voiceOf(set.id, number, word)
        if (now.turn !== turn) return
        now.speaker.play(sound)
        now.speaker.whenFinished(() => now.turn === turn && update({ playing: null }))
      } catch (error) {
        if (now.turn === turn) update({ playing: null, problem: (error as Error).message })
      }
    },
    [set.id, number, quiet, update],
  )

  const hearYours = useCallback(() => {
    if (!state.yours) return
    const turn = quiet()
    const player = (live.current.player = new Audio(state.yours))
    const over = () => live.current.turn === turn && update({ playing: null })
    player.onended = over
    player.play().catch(over)
    update({ playing: 'yours', problem: '' })
  }, [state.yours, quiet, update])

  const finish = useCallback(async () => {
    const now = live.current
    if (!now.mic) return
    const turn = quiet()
    const { blocks } = now
    now.tape.erase()
    now.tape = new Tape()
    blocks.forEach((block) => now.tape.add(block))
    update({ stage: 'checking' })
    try {
      const result = await check(set.id, number, new Blob(blocks))
      if (now.turn !== turn) return
      const yours = result.heard ? now.tape.cut({ start: 0, end: Infinity }) : null
      if (result.heard && now.first) {
        now.first = false
        answered() // It keeps the streak, like any spoken answer.
      }
      setState((before) => {
        const { [number]: _, ...others } = before.unclear
        const unclear = !result.heard ? before.unclear : result.word === null ? others : { ...others, [number]: result.word }
        return { ...before, stage: 'ready', result, yours, unclear }
      })
      if (result.word !== null) void hear(result.word)
    } catch (error) {
      if (now.turn === turn) update({ stage: 'ready', problem: (error as Error).message })
    }
  }, [set.id, number, quiet, update, hear])

  const say = useCallback(async () => {
    const turn = quiet()
    const now = live.current
    now.speaker ??= new Speaker()
    now.blocks = []
    update({ stage: 'opening', playing: null, result: null, yours: null, problem: '' })
    try {
      const mic = await Mic.open((block) => {
        if (now.turn !== turn) return
        now.blocks.push(block)
        if (now.blocks.length >= LONGEST) void finish()
      })
      if (now.turn !== turn) return mic.close() // They left.
      now.mic = mic
      update({ stage: 'recording' })
    } catch (error) {
      if (now.turn === turn) update({ stage: 'ready', problem: explain(error) })
    }
  }, [quiet, update, finish])

  const next = useCallback(() => {
    quiet()
    setState((now) => ({ ...now, ...START, place: now.place + 1 }))
  }, [quiet])

  /** The sentences that still had an unclear word, once more. */
  const repeat = useCallback(() => {
    quiet()
    setState((now) => ({ ...now, ...START, place: 0, queue: now.queue.filter((n) => n in now.unclear), unclear: {} }))
  }, [quiet])

  const level: Level = useCallback(() => {
    const { mic, speaker } = live.current
    return (mic ?? speaker)?.level() ?? 0
  }, [])

  return { ...state, number, level, hear, hearYours, say, finish, next, repeat }
}
