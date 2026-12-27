import { useCallback, useEffect, useRef, useState } from 'react'
import { type Level, Mic } from './audio'
import { SECONDS, type Topic } from './topics'
import { answered, remember } from './memory'
import { Tape } from './tape'
import { explain, type Result } from './useConversation'

export type Stage = 'ready' | 'connecting' | 'thinking' | 'speaking' | 'writing' | 'report' | 'care'

type State = {
  stage: Stage
  left: number // Seconds left to think or to speak.
  text: string // A problem, or words of care.
  result: Result | null
  audio: (string | null)[] // One for each take that counted.
  open: boolean // The coach still waits for a second take.
}

const START: State = { stage: 'ready', left: 0, text: '', result: null, audio: [], open: false }
const BLOCKS = SECONDS * 10 // The microphone sends ten a second.
const WAIT_FOR_REPORT = 45_000 // Milliseconds.
const PRACTISE = 2 // Mistakes from one talk that come back in later chats.
const LOST = 'The connection was lost. Please try again.'

type Live = { socket?: WebSocket; mic?: Mic; timer?: number; sent: number; speaking: boolean; first: boolean }
type Message = { type: 'ready' } | { type: 'problem'; text: string } | { type: 'care'; text: string } | ({ type: 'report' } & Result)

/** One topic, spoken on twice. See server/challenge_session.py. */
export function useChallenge(topic: Topic | null, onFirstTalk: () => void) {
  const [state, setState] = useState(START)
  const live = useRef<Live>({ sent: 0, speaking: false, first: true })
  const tapes = useRef<Tape[]>([])

  const quiet = useCallback(() => {
    const now = live.current
    window.clearInterval(now.timer)
    now.mic?.close()
    now.mic = undefined
    now.speaking = false
  }, [])

  const leave = useCallback(() => {
    quiet()
    const { socket } = live.current
    live.current = { sent: 0, speaking: false, first: true }
    if (socket) {
      socket.onclose = socket.onmessage = null
      socket.close()
    }
    tapes.current.forEach((tape) => tape.erase())
    tapes.current = []
    setState(START)
  }, [quiet])
  useEffect(() => leave, [leave])

  /** Back to the report if there is one, or else to the topic. */
  const stopTake = useCallback(
    (text: string, open = true) => {
      quiet()
      setState((now) => ({ ...now, stage: now.result ? 'report' : 'ready', text, open: open && now.open }))
    },
    [quiet],
  )

  const finish = useCallback(() => {
    const { socket } = live.current
    if (!live.current.speaking) return
    quiet()
    socket?.send('done')
    setState((now) => ({ ...now, stage: 'writing' }))
    live.current.timer = window.setTimeout(() => {
      socket?.close()
    }, WAIT_FOR_REPORT)
  }, [quiet])

  const speak = useCallback(() => {
    const now = live.current
    window.clearInterval(now.timer)
    now.sent = 0
    now.speaking = true
    tapes.current.push(new Tape())
    setState((before) => ({ ...before, stage: 'speaking', left: SECONDS }))
  }, [])

  const hear = useCallback(
    (block: ArrayBuffer) => {
      const now = live.current
      if (!now.speaking || now.socket?.readyState !== WebSocket.OPEN) return
      tapes.current.at(-1)?.add(block)
      now.socket.send(block)
      now.sent += 1
      if (now.sent % 10 === 0) setState((before) => ({ ...before, left: SECONDS - now.sent / 10 }))
      if (now.sent >= BLOCKS) finish()
    },
    [finish],
  )

  const think = useCallback(
    (seconds: number) => {
      const ends = Date.now() + seconds * 1000
      setState((now) => ({ ...now, stage: 'thinking', left: seconds }))
      live.current.timer = window.setInterval(() => {
        const left = Math.ceil((ends - Date.now()) / 1000)
        if (left <= 0) speak()
        else setState((now) => (now.left === left ? now : { ...now, left }))
      }, 100)
    },
    [speak],
  )

  /** Asks for the microphone, then for a place, then counts down. */
  const take = useCallback(
    async (thinkFor: number) => {
      if (!topic) return
      const now = live.current
      setState((before) => ({ ...before, stage: 'connecting', text: '' }))
      try {
        const mic = await Mic.open(hear)
        if (live.current !== now) return mic.close() // They left.
        now.mic = mic
      } catch (error) {
        if (live.current === now) stopTake(explain(error))
        return
      }
      if (now.socket?.readyState === WebSocket.OPEN) {
        now.socket.onmessage = listen
        now.socket.send('take')
        return
      }
      const scheme = location.protocol === 'https:' ? 'wss' : 'ws'
      const socket = new WebSocket(`${scheme}://${location.host}/challenge`)
      now.socket = socket
      socket.onopen = () => {
        socket.send(JSON.stringify(topic))
        socket.send('take')
        setState((before) => ({ ...before, open: true }))
      }
      socket.onmessage = listen
      socket.onclose = () => {
        quiet()
        setState((before) => {
          if (before.stage === 'report' || before.stage === 'ready' || before.stage === 'care') return { ...before, open: false }
          return { ...before, stage: before.result ? 'report' : 'ready', text: LOST, open: false }
        })
      }

      function listen({ data }: MessageEvent<string>) {
        const message = JSON.parse(data) as Message
        if (message.type === 'ready') return think(thinkFor)
        window.clearTimeout(now.timer)
        if (message.type === 'care') {
          quiet()
          setState((before) => ({ ...before, stage: 'care', text: message.text }))
        } else if (message.type === 'problem') {
          tapes.current.pop()?.erase()
          stopTake(message.text)
        } else {
          const { report, kept, new_year } = message
          const take = tapes.current.at(-1)?.cut({ start: 0, end: Infinity }) ?? null
          if (now.first) {
            now.first = false
            answered()
            onFirstTalk()
            for (const mistake of report.mistakes.slice(0, PRACTISE)) remember(mistake, 'everyday')
          }
          const open = report.challenge?.second === null
          setState((before) => ({ ...before, stage: 'report', result: { report, kept, new_year: new_year ?? before.result?.new_year }, audio: [...before.audio, take], open }))
        }
      }
    },
    [topic, hear, think, quiet, stopTake, onFirstTalk],
  )

  const level: Level = useCallback(() => (live.current.speaking ? (live.current.mic?.level() ?? 0) : 0), [])

  return { ...state, level, take, speak, finish, leave }
}
