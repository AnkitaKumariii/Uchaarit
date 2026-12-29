import { useCallback, useEffect, useRef, useState } from 'react'
import type { ConversationAgent } from '@sarvam/voice-agents-sdk/browser'
import { explain } from './useConversation'

/** Our agent at Sarvam. See server/guide.py. */
export type GuideAgent = { org_id: string; workspace_id: string; app_id: string; seconds: number }
export type Line = { from: 'guide' | 'you'; text: string }

const RATE = 16_000
const WAIT = 15 // Seconds, for Sarvam to pick up.
const LOST = 'The connection to our guide was lost. Please try again.'

/** Null when the guide is off, or when we can't tell. */
export const findGuide = (): Promise<GuideAgent | null> =>
  fetch('/guide').then(
    (answer) => (answer.ok ? answer.json() : null),
    () => null,
  )

/** One call at a time with our voice agent. Only the address of the call comes from our server. The sound goes to Sarvam directly. */
export function useGuide({ org_id, workspace_id, app_id, seconds }: GuideAgent) {
  const [stage, setStage] = useState<'off' | 'opening' | 'talking'>('off')
  const [left, setLeft] = useState(seconds)
  const [lines, setLines] = useState<Line[]>([])
  const [problem, setProblem] = useState('')
  const live = useRef<{ call?: ConversationAgent; clock?: number; turn: number }>({ turn: 0 })

  const hangUp = useCallback(() => {
    const { call, clock } = live.current
    window.clearInterval(clock)
    live.current = { turn: live.current.turn + 1 }
    call?.stop().catch(console.warn)
  }, [])
  useEffect(() => hangUp, [hangUp])

  const stop = useCallback(() => {
    hangUp()
    setStage('off')
  }, [hangUp])

  const start = useCallback(async () => {
    hangUp()
    const { turn } = live.current
    const over = () => live.current.turn !== turn
    const fail = (message: string) => {
      if (over()) return
      stop()
      setProblem(message)
    }
    setProblem('')
    setLines([])
    setLeft(seconds)
    setStage('opening')
    try {
      // Before the call, so that a blocked microphone does not use one up.
      const sound = await navigator.mediaDevices.getUserMedia({ audio: true })
      sound.getTracks().forEach((track) => track.stop())
    } catch (error) {
      return fail(explain(error))
    }
    try {
      const { BrowserAudioInterface, ConversationAgent, InteractionType } = await import('@sarvam/voice-agents-sdk/browser')
      if (over()) return
      const call = new ConversationAgent({
        apiKey: '', // It stays on our server, which adds it.
        baseUrl: `${location.origin}/guide/`,
        customHeaders: { 'X-Uchaarit': 'guide' },
        platform: 'browser',
        config: {
          org_id,
          workspace_id,
          app_id,
          user_identifier_type: 'custom',
          user_identifier: crypto.randomUUID(), // A new one for each call, so it says nothing about them.
          interaction_type: InteractionType.CALL,
          input_sample_rate: RATE,
          output_sample_rate: RATE,
        },
        audioInterface: new BrowserAudioInterface(RATE),
        transcriptCallback: async ({ role, content }) => {
          if (!over() && content.trim()) setLines((before) => [...before, { from: role === 'user' ? 'you' : 'guide', text: content }])
        },
        endCallback: async () => {
          if (!over()) stop()
        },
      })
      live.current.call = call
      await call.start()
      if (over()) return void call.stop() // They left while it was ringing.
      if (!(await call.waitForConnect(WAIT))) return fail(LOST)
      if (over()) return
      setStage('talking')
      const end = Date.now() + seconds * 1000
      live.current.clock = window.setInterval(() => {
        const now = Math.ceil((end - Date.now()) / 1000)
        if (now <= 0) stop()
        else setLeft(now)
      }, 500)
      await call.waitForDisconnect()
      if (!over()) stop()
    } catch (error) {
      console.warn(error)
      fail(/"detail":"([^"]+)"/.exec(String(error))?.[1] ?? LOST)
    }
  }, [org_id, workspace_id, app_id, seconds, hangUp, stop])

  return { stage, left, lines, problem, start, stop }
}
