import { useCallback, useEffect, useRef, useState } from 'react'
import { type Level, Mic } from './audio'
import { Tape } from './tape'
import { explain } from './useConversation'

const A_SECOND = 10 // The microphone sends ten blocks a second.

type Live = { mic?: Mic; tape: Tape; blocks: ArrayBuffer[]; turn: number }

/** One recording at a time. It stops by itself after the longest time, in seconds. onSound gets the sound for the server, and an
 *  address where this tab can play it until the next recording. */
export function useRecorder(longest: number, onSound: (sound: Blob, yours: string) => void) {
  const [stage, setStage] = useState<'off' | 'opening' | 'recording'>('off')
  const [seconds, setSeconds] = useState(0)
  const [problem, setProblem] = useState('')
  const live = useRef<Live>({ tape: new Tape(), blocks: [], turn: 0 })

  const quiet = useCallback(() => {
    live.current.mic?.close()
    live.current.mic = undefined
    return ++live.current.turn
  }, [])

  useEffect(
    () => () => {
      quiet()
      live.current.tape.erase()
    },
    [quiet],
  )

  const finish = useCallback(() => {
    const { mic, tape, blocks } = live.current
    if (!mic) return
    quiet()
    setStage('off')
    onSound(new Blob(blocks), tape.cut({ start: 0, end: Infinity }))
  }, [quiet, onSound])

  const start = useCallback(async () => {
    const turn = quiet()
    const now = live.current
    now.tape.erase()
    now.tape = new Tape()
    now.blocks = []
    setSeconds(0)
    setProblem('')
    setStage('opening')
    try {
      const mic = await Mic.open((block) => {
        if (now.turn !== turn || !now.mic) return
        now.tape.add(block)
        now.blocks.push(block)
        setSeconds(Math.floor(now.blocks.length / A_SECOND))
        if (now.blocks.length >= longest * A_SECOND) finish()
      })
      if (now.turn !== turn) return mic.close() // They left.
      now.mic = mic
      setStage('recording')
    } catch (error) {
      if (now.turn !== turn) return
      setProblem(explain(error))
      setStage('off')
    }
  }, [longest, quiet, finish])

  const level: Level = useCallback(() => live.current.mic?.level() ?? 0, [])

  return { stage, seconds, problem, level, start, finish }
}
