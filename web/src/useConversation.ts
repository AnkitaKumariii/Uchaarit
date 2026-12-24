import { useCallback, useEffect, useRef, useState } from 'react'
import { type Level, Mic, Speaker } from './audio'

export type Mode = 'everyday' | 'interview'
export type Turn = 'connecting' | 'listening' | 'thinking' | 'speaking'

export type Fix = { said: string; better: string; why: string }

export type Delivery = {
  words: number
  seconds: number
  long_pauses: number
  longest_pause: number
  words_between_pauses: number
  fillers: number
}

export type Answer = {
  id: number
  text: string
  delivery: Delivery | null
  replySeconds: number | null
  fix?: Fix | null // undefined while we wait, null when there is nothing to fix
}

type ServerMessage =
  | { type: 'state'; state: Turn }
  | { type: 'coach'; text: string }
  | { type: 'you'; text: string; final: false }
  | {
      type: 'you'
      text: string
      final: true
      answer: number
      delivery: Delivery | null
      reply_seconds: number | null
    }
  | { type: 'fix'; answer: number; fix: Fix | null }
  | { type: 'hint' | 'notice'; text: string }
  | { type: 'ended'; message: string }
  | { type: 'audio_end' }

type View = {
  turn: Turn
  coach: string
  you: string
  hint: string
  notice: string
  answers: Answer[]
}

const START: View = { turn: 'connecting', coach: '', you: '', hint: '', notice: '', answers: [] }

function update(view: View, message: ServerMessage): View {
  switch (message.type) {
    case 'state':
      return { ...view, turn: message.state, hint: message.state === 'listening' ? view.hint : '' }
    case 'coach':
      return { ...view, coach: message.text, notice: '' }
    case 'you': {
      if (!message.final) return { ...view, you: message.text, hint: '', notice: '' }
      const { answer: id, text, delivery, reply_seconds: replySeconds } = message
      return { ...view, you: '', hint: '', answers: [...view.answers, { id, text, delivery, replySeconds }] }
    }
    case 'fix':
      return {
        ...view,
        answers: view.answers.map((a) => (a.id === message.answer ? { ...a, fix: message.fix } : a)),
      }
    case 'hint':
      return { ...view, hint: message.text }
    case 'notice':
      return { ...view, notice: message.text }
    default:
      return view
  }
}

function explain(error: unknown): string {
  const name = error instanceof DOMException ? error.name : ''
  if (name === 'NotAllowedError')
    return 'The microphone is blocked. Click the icon next to the web address, allow the microphone, and try again.'
  if (name === 'NotFoundError') return 'No microphone was found. Connect one and try again.'
  return 'The microphone could not start. Try again in Chrome.'
}

export function useConversation() {
  const [mode, setMode] = useState<Mode | null>(null)
  const [view, setView] = useState(START)
  const [ending, setEnding] = useState('')
  const live = useRef<{ socket?: WebSocket; mic?: Mic; speaker?: Speaker }>({})

  const stop = useCallback((message = '') => {
    const { socket, mic, speaker } = live.current
    live.current = {}
    if (socket) {
      socket.onclose = socket.onmessage = null
      socket.close()
    }
    mic?.close()
    speaker?.close()
    setMode(null)
    setEnding(message)
  }, [])

  const start = useCallback(
    async (chosen: Mode) => {
      const session: typeof live.current = { speaker: new Speaker() }
      live.current = session
      setView(START)
      setEnding('')
      setMode(chosen)

      const send = (data: ArrayBuffer | string) => {
        if (session.socket?.readyState === WebSocket.OPEN) session.socket.send(data)
      }

      try {
        session.mic = await Mic.open(send)
      } catch (error) {
        if (live.current === session) stop(explain(error))
        return
      }
      if (live.current !== session) {
        session.mic.close()
        return
      }

      const scheme = location.protocol === 'https:' ? 'wss' : 'ws'
      const socket = new WebSocket(`${scheme}://${location.host}/talk/${chosen}`)
      session.socket = socket
      socket.binaryType = 'arraybuffer'
      socket.onclose = () => stop('The coach is not reachable. Check that the server is still running.')
      socket.onmessage = ({ data }: MessageEvent<ArrayBuffer | string>) => {
        if (typeof data !== 'string') return session.speaker?.play(data)
        const message = JSON.parse(data) as ServerMessage
        if (message.type === 'ended') stop(message.message)
        else if (message.type === 'audio_end') session.speaker?.whenFinished(() => send('playback_ended'))
        else setView((now) => update(now, message))
      }
    },
    [stop],
  )

  const done = useCallback(() => live.current.socket?.send('done'), [])
  const level: Level = useCallback(() => {
    const { mic, speaker } = live.current
    return Math.max(mic?.level() ?? 0, speaker?.level() ?? 0)
  }, [])

  useEffect(() => () => stop(), [stop])

  return { mode, view, ending, start, stop, done, level }
}
